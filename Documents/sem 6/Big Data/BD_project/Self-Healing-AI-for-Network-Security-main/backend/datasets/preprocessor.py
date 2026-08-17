"""
datasets/preprocessor.py
========================
Full Spark-based preprocessing pipeline for all 8 CICIDS2017 CSV files.
Produces a clean, balanced Pandas DataFrame ready for model training.
"""
import logging
import numpy as np
import pandas as pd
from typing import Tuple, List

from pyspark.sql import SparkSession, DataFrame as SparkDF
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType

from backend.core.config import settings

logger = logging.getLogger(__name__)

# ── 75 discriminative features from CICIDS2017 ────────────────────────────────
FEATURE_COLS: List[str] = [
    "Destination Port", "Flow Duration", "Total Fwd Packets",
    "Total Backward Packets", "Total Length of Fwd Packets",
    "Total Length of Bwd Packets", "Fwd Packet Length Max",
    "Fwd Packet Length Min", "Fwd Packet Length Mean", "Fwd Packet Length Std",
    "Bwd Packet Length Max", "Bwd Packet Length Min", "Bwd Packet Length Mean",
    "Bwd Packet Length Std", "Flow Bytes/s", "Flow Packets/s",
    "Flow IAT Mean", "Flow IAT Std", "Flow IAT Max", "Flow IAT Min",
    "Fwd IAT Total", "Fwd IAT Mean", "Fwd IAT Std", "Fwd IAT Max", "Fwd IAT Min",
    "Bwd IAT Total", "Bwd IAT Mean", "Bwd IAT Std", "Bwd IAT Max", "Bwd IAT Min",
    "Fwd PSH Flags", "Bwd PSH Flags", "Fwd URG Flags", "Bwd URG Flags",
    "Fwd Header Length", "Bwd Header Length", "Fwd Packets/s", "Bwd Packets/s",
    "Min Packet Length", "Max Packet Length", "Packet Length Mean",
    "Packet Length Std", "Packet Length Variance", "FIN Flag Count",
    "SYN Flag Count", "RST Flag Count", "PSH Flag Count", "ACK Flag Count",
    "URG Flag Count", "CWE Flag Count", "ECE Flag Count", "Down/Up Ratio",
    "Average Packet Size", "Avg Fwd Segment Size", "Avg Bwd Segment Size",
    "Fwd Avg Bytes/Bulk", "Fwd Avg Packets/Bulk", "Fwd Avg Bulk Rate",
    "Bwd Avg Bytes/Bulk", "Bwd Avg Packets/Bulk", "Bwd Avg Bulk Rate",
    "Subflow Fwd Packets", "Subflow Fwd Bytes", "Subflow Bwd Packets",
    "Subflow Bwd Bytes", "Init_Win_bytes_forward", "Init_Win_bytes_backward",
    "act_data_pkt_fwd", "min_seg_size_forward",
    "Active Mean", "Active Std", "Active Max", "Active Min",
    "Idle Mean", "Idle Std", "Idle Max", "Idle Min",
]

# Normalised label mapping (handles encoding artifacts in CICIDS2017)
LABEL_MAP = {
    "benign":                           "BENIGN",
    "ddos":                             "DDoS",
    "dos hulk":                         "DoS",
    "dos goldeneye":                    "DoS",
    "dos slowloris":                    "DoS",
    "dos slowhttptest":                 "DoS",
    "heartbleed":                       "Heartbleed",
    "portscan":                         "PortScan",
    "ftp-patator":                      "BruteForce",
    "ssh-patator":                      "BruteForce",
    "web attack \x96 brute force":      "WebAttack",
    "web attack \x96 xss":              "WebAttack",
    "web attack \x96 sql injection":    "WebAttack",
    "web attack - brute force":         "WebAttack",
    "web attack - xss":                 "WebAttack",
    "web attack - sql injection":       "WebAttack",
    "web attack \u2013 brute force":    "WebAttack",
    "web attack \u2013 xss":            "WebAttack",
    "web attack \u2013 sql injection":  "WebAttack",
    "infiltration":                     "Infiltration",
    "bot":                              "Botnet",
}


def _normalise_label(label: str) -> str:
    if label is None:
        return "Unknown"
    key = label.strip().lower()
    return LABEL_MAP.get(key, "Unknown")


def _get_spark() -> SparkSession:
    return (
        SparkSession.builder
        .appName("CyberDefense-Preprocessor")
        .config("spark.driver.memory", "4g")
        .config("spark.executor.memory", "4g")
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )


def load_and_merge(spark: SparkSession) -> SparkDF:
    """Load all CICIDS2017 CSV files and union them into one DataFrame."""
    frames = []
    for fname in settings.DATASET_FILES:
        path = settings.DATA_DIR / fname
        if not path.exists():
            logger.warning("Skipping missing file: %s", path)
            continue
        logger.info("Loading %s …", fname)
        df = spark.read.csv(
            str(path), header=True, inferSchema=True,
            ignoreLeadingWhiteSpace=True, ignoreTrailingWhiteSpace=True,
        )
        # Strip whitespace from column names
        for old in df.columns:
            stripped = old.strip()
            if old != stripped:
                df = df.withColumnRenamed(old, stripped)
        frames.append(df)

    if not frames:
        raise FileNotFoundError(f"No dataset files found in {settings.DATA_DIR}")

    # Union on common columns
    merged = frames[0]
    for f in frames[1:]:
        common = list(set(merged.columns) & set(f.columns))
        merged = merged.select(common).union(f.select(common))

    logger.info("Total rows after merge: %d", merged.count())
    return merged


def clean_and_engineer(df: SparkDF) -> Tuple[SparkDF, List[str]]:
    """Clean data, normalise labels, replace inf/NaN, return available features."""
    # Normalise labels
    norm_udf = F.udf(_normalise_label)
    df = df.withColumn("Label", norm_udf(F.col("Label")))
    df = df.filter(F.col("Label").isNotNull() & (F.col("Label") != "Unknown"))

    # Identify available feature columns
    available = [c for c in FEATURE_COLS if c in df.columns]

    # Cast to double, replace inf with null, then drop nulls
    for col in available:
        df = df.withColumn(
            col,
            F.when(F.col(col).isin([float("inf"), float("-inf")]), None)
             .otherwise(F.col(col).cast(DoubleType()))
        )

    df = df.dropna(subset=available)
    df = df.dropDuplicates()
    logger.info("Rows after cleaning: %d | Features: %d", df.count(), len(available))
    return df, available


def build_training_dataset(
    max_rows_per_class: int = 80_000,
) -> Tuple[pd.DataFrame, List[str]]:
    """
    Full Spark preprocessing pipeline.

    Returns
    -------
    df_pandas : pd.DataFrame  – cleaned, balanced dataset
    feature_cols : List[str]  – feature column names
    """
    spark = _get_spark()
    spark.sparkContext.setLogLevel("WARN")

    logger.info("Starting Spark preprocessing pipeline …")
    df = load_and_merge(spark)
    df, feature_cols = clean_and_engineer(df)

    # Balance classes
    labels = [r["Label"] for r in df.select("Label").distinct().collect()]
    balanced_parts = []
    for lbl in labels:
        subset = df.filter(F.col("Label") == lbl)
        cnt = subset.count()
        if cnt > max_rows_per_class:
            subset = subset.sample(fraction=max_rows_per_class / cnt, seed=42)
        balanced_parts.append(subset)

    balanced = balanced_parts[0]
    for part in balanced_parts[1:]:
        balanced = balanced.union(part)

    balanced = balanced.select(feature_cols + ["Label"])
    logger.info("Balanced dataset: %d rows", balanced.count())

    df_pandas = balanced.toPandas()
    df_pandas[feature_cols] = (
        df_pandas[feature_cols]
        .apply(pd.to_numeric, errors="coerce")
        .fillna(0)
        .replace([np.inf, -np.inf], 0)
    )

    spark.stop()
    logger.info("Spark preprocessing complete.")
    return df_pandas, feature_cols
