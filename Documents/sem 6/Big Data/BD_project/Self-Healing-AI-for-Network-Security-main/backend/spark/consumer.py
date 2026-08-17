"""
spark/consumer.py
=================
PySpark Structured Streaming consumer.
Reads JSON from Kafka → runs ensemble AI inference → stores results in MongoDB
→ publishes alerts back to Kafka → triggers self-healing engine.

Run:
    python -m backend.spark.consumer
"""
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType, LongType,
)

from backend.core.config import settings
from backend.datasets.preprocessor import FEATURE_COLS
from backend.ai_models.inference import predict, models_ready
from backend.services.healing_engine import HealingEngine
from backend.alerts.alert_manager import AlertManager

logger = logging.getLogger(__name__)

# ── Severity mapping ──────────────────────────────────────────────────────────
SEVERITY_MAP = {
    "BENIGN":      "INFO",
    "DDoS":        "CRITICAL",
    "DoS":         "CRITICAL",
    "Heartbleed":  "CRITICAL",
    "Infiltration":"CRITICAL",
    "WebAttack":   "HIGH",
    "PortScan":    "HIGH",
    "BruteForce":  "HIGH",
    "Botnet":      "HIGH",
}


def _get_severity(label: str) -> str:
    return SEVERITY_MAP.get(label, "MEDIUM")


def _build_schema() -> StructType:
    fields = [
        StructField("source_ip",      StringType(), True),
        StructField("destination_ip", StringType(), True),
        StructField("Label",          StringType(), True),
        StructField("timestamp",      DoubleType(), True),
    ]
    for feat in FEATURE_COLS:
        fields.append(StructField(feat, DoubleType(), True))
    return StructType(fields)


def process_batch(spark_df, batch_id: int):
    """Process one micro-batch from Kafka."""
    if not models_ready():
        logger.warning("[Batch %d] Models not ready – skipping.", batch_id)
        return

    pandas_df = spark_df.toPandas()
    if pandas_df.empty:
        return

    logger.info("[Batch %d] Processing %d records …", batch_id, len(pandas_df))

    healing = HealingEngine()
    alert_mgr = AlertManager()

    for _, row in pandas_df.iterrows():
        record = row.to_dict()
        result = predict(record)

        label     = result["ensemble_label"]
        severity  = _get_severity(label)
        src_ip    = str(record.get("source_ip", "0.0.0.0"))
        dst_ip    = str(record.get("destination_ip", "0.0.0.0"))
        ts        = datetime.now(timezone.utc).isoformat()

        # Store prediction (fire-and-forget via sync pymongo for Spark workers)
        _store_prediction_sync({
            "timestamp":   ts,
            "source_ip":   src_ip,
            "dest_ip":     dst_ip,
            "label":       label,
            "confidence":  result["confidence"],
            "is_anomaly":  result["is_anomaly"],
            "severity":    severity,
            "rf_label":    result["rf_label"],
            "ann_label":   result["ann_label"],
            "lstm_label":  result["lstm_label"],
        })

        # Trigger alert + healing for non-benign traffic
        if label != "BENIGN":
            alert = {
                "timestamp":   ts,
                "source_ip":   src_ip,
                "dest_ip":     dst_ip,
                "attack_type": label,
                "severity":    severity,
                "confidence":  result["confidence"],
                "is_anomaly":  result["is_anomaly"],
            }
            alert_mgr.dispatch_sync(alert)
            healing.execute_sync(src_ip, label, severity)

    logger.info("[Batch %d] Done.", batch_id)


def _store_prediction_sync(doc: dict):
    """Synchronous MongoDB insert for use inside Spark workers."""
    try:
        from pymongo import MongoClient
        client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=2000)
        db = client[settings.MONGO_DB]
        db["predictions"].insert_one(doc)
        client.close()
    except Exception as exc:
        logger.error("MongoDB insert failed: %s", exc)


def start_consumer():
    spark = (
        SparkSession.builder
        .appName("CyberDefense-StreamConsumer")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.driver.memory", "2g")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    schema = _build_schema()

    raw = (
        spark.readStream
        .format("kafka")
        .option("kafka.bootstrap.servers", settings.KAFKA_BOOTSTRAP_SERVERS)
        .option("subscribe", settings.KAFKA_TOPIC_PACKETS)
        .option("startingOffsets", "latest")
        .option("failOnDataLoss", "false")
        .load()
    )

    parsed = (
        raw.select(F.from_json(F.col("value").cast("string"), schema).alias("d"))
           .select("d.*")
    )

    query = (
        parsed.writeStream
        .foreachBatch(process_batch)
        .option("checkpointLocation", str(settings.LOG_DIR / "spark_checkpoint"))
        .trigger(processingTime="5 seconds")
        .start()
    )

    logger.info("Spark consumer running. Waiting for Kafka messages …")
    query.awaitTermination()


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    start_consumer()
