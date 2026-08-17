"""
kafka/producer.py
=================
Streams rows from all 8 CICIDS2017 CSV files to the Kafka
'network-packets' topic, simulating real-time network traffic.

Run:
    python -m backend.kafka.producer
"""
import json
import logging
import random
import time
from pathlib import Path

import pandas as pd
from kafka import KafkaProducer
from kafka.errors import NoBrokersAvailable

from backend.core.config import settings
from backend.datasets.preprocessor import FEATURE_COLS

logger = logging.getLogger(__name__)


def _json_serializer(data: dict) -> bytes:
    return json.dumps(data, default=str).encode("utf-8")


def _random_ip() -> str:
    return f"{random.randint(1,223)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"


def _get_producer(retries: int = 5) -> KafkaProducer:
    for attempt in range(retries):
        try:
            return KafkaProducer(
                bootstrap_servers=[settings.KAFKA_BOOTSTRAP_SERVERS],
                value_serializer=_json_serializer,
                linger_ms=5,
                batch_size=16384,
                retries=3,
            )
        except NoBrokersAvailable:
            logger.warning("Kafka not available (attempt %d/%d). Retrying in 5s …", attempt + 1, retries)
            time.sleep(5)
    raise RuntimeError("Could not connect to Kafka after multiple retries.")


def start_streaming(delay: float = 0.02):
    """
    Continuously stream all CICIDS2017 rows to Kafka.
    Loops forever to simulate live traffic.
    """
    producer = _get_producer()
    logger.info("Kafka producer started → topic '%s'", settings.KAFKA_TOPIC_PACKETS)

    total_sent = 0
    while True:
        for fname in settings.DATASET_FILES:
            path = settings.DATA_DIR / fname
            if not path.exists():
                logger.warning("Skipping missing file: %s", path)
                continue

            logger.info("Streaming %s …", fname)
            try:
                df = pd.read_csv(path, low_memory=False, encoding="utf-8",
                                 on_bad_lines="skip")
                df.columns = df.columns.str.strip()

                # Keep only needed columns
                cols = [c for c in FEATURE_COLS if c in df.columns] + ["Label"]
                df = df[cols].copy()
                df.replace([float("inf"), float("-inf")], 0, inplace=True)
                df.fillna(0, inplace=True)

                for _, row in df.iterrows():
                    record = row.to_dict()
                    record["source_ip"]      = _random_ip()
                    record["destination_ip"] = f"192.168.{random.randint(1,5)}.{random.randint(1,254)}"
                    record["timestamp"]      = time.time()

                    producer.send(settings.KAFKA_TOPIC_PACKETS, record)
                    total_sent += 1

                    if total_sent % 5000 == 0:
                        logger.info("Sent %d messages …", total_sent)

                    time.sleep(delay)

            except Exception as exc:
                logger.error("Error streaming %s: %s", fname, exc)

        logger.info("Completed one full pass (%d messages). Restarting …", total_sent)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    start_streaming()
