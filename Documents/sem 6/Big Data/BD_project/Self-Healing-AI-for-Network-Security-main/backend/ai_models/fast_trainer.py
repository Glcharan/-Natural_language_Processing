"""
fast_trainer.py
===============
Trains all AI models directly with pandas (no Spark/Kafka needed).
Uses all 8 CICIDS2017 CSV files. Runs in ~5-10 minutes.

Run:
    py -m backend.ai_models.fast_trainer
"""
import sys
import os
import logging
import warnings
import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score, f1_score

warnings.filterwarnings("ignore")
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from backend.core.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── Feature columns ───────────────────────────────────────────────────────────
FEATURES = [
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
    "Init_Win_bytes_forward", "Init_Win_bytes_backward",
    "act_data_pkt_fwd", "min_seg_size_forward",
    "Active Mean", "Active Std", "Active Max", "Active Min",
    "Idle Mean", "Idle Std", "Idle Max", "Idle Min",
]

# Label normalisation map
LABEL_MAP = {
    "benign":                        "BENIGN",
    "ddos":                          "DDoS",
    "dos hulk":                      "DoS",
    "dos goldeneye":                 "DoS",
    "dos slowloris":                 "DoS",
    "dos slowhttptest":              "DoS",
    "heartbleed":                    "Heartbleed",
    "portscan":                      "PortScan",
    "ftp-patator":                   "BruteForce",
    "ssh-patator":                   "BruteForce",
    "bot":                           "Botnet",
    "infiltration":                  "Infiltration",
    "web attack \x96 brute force":   "WebAttack",
    "web attack \x96 xss":           "WebAttack",
    "web attack \x96 sql injection": "WebAttack",
    "web attack - brute force":      "WebAttack",
    "web attack - xss":              "WebAttack",
    "web attack - sql injection":    "WebAttack",
}

MAX_PER_CLASS = 30_000   # cap per class for speed


def normalise_label(lbl: str) -> str:
    return LABEL_MAP.get(str(lbl).strip().lower(), "Unknown")


# ── Step 1: Load all CSVs ─────────────────────────────────────────────────────
def load_dataset() -> pd.DataFrame:
    frames = []
    for fname in settings.DATASET_FILES:
        path = settings.DATA_DIR / fname
        if not path.exists():
            logger.warning("Skipping missing: %s", fname)
            continue
        logger.info("Loading %s …", fname)
        df = pd.read_csv(path, low_memory=False, encoding="utf-8",
                         on_bad_lines="skip")
        df.columns = df.columns.str.strip()
        frames.append(df)

    combined = pd.concat(frames, ignore_index=True)
    logger.info("Total rows loaded: %d", len(combined))
    return combined


# ── Step 2: Clean & engineer ──────────────────────────────────────────────────
def preprocess(df: pd.DataFrame):
    df["Label"] = df["Label"].apply(normalise_label)
    df = df[df["Label"] != "Unknown"]

    # Keep only available features
    avail = [c for c in FEATURES if c in df.columns]
    logger.info("Using %d / %d features", len(avail), len(FEATURES))

    df = df[avail + ["Label"]].copy()
    df[avail] = df[avail].apply(pd.to_numeric, errors="coerce")
    df.replace([np.inf, -np.inf], np.nan, inplace=True)
    df.dropna(inplace=True)
    df.drop_duplicates(inplace=True)

    logger.info("Rows after cleaning: %d", len(df))

    # Balance classes
    parts = []
    for lbl, grp in df.groupby("Label"):
        if len(grp) > MAX_PER_CLASS:
            grp = grp.sample(MAX_PER_CLASS, random_state=42)
        parts.append(grp)
        logger.info("  %-15s  %d rows", lbl, len(grp))

    balanced = pd.concat(parts, ignore_index=True).sample(
        frac=1, random_state=42
    )
    logger.info("Balanced dataset: %d rows", len(balanced))
    return balanced, avail


# ── Step 3: Train Random Forest ───────────────────────────────────────────────
def train_rf(X_tr, X_te, y_tr, y_te, le):
    logger.info("Training Random Forest (150 trees) …")
    rf = RandomForestClassifier(
        n_estimators=150, max_depth=20, min_samples_leaf=3,
        class_weight="balanced", n_jobs=-1, random_state=42,
    )
    rf.fit(X_tr, y_tr)
    preds = rf.predict(X_te)
    acc = accuracy_score(y_te, preds)
    f1  = f1_score(y_te, preds, average="weighted")
    logger.info("RF  Accuracy=%.4f  F1=%.4f", acc, f1)
    print(classification_report(y_te, preds, target_names=le.classes_))
    joblib.dump(rf, settings.RF_MODEL_PATH)
    logger.info("Saved → %s", settings.RF_MODEL_PATH)
    return rf


# ── Step 4: Train ANN ─────────────────────────────────────────────────────────
def train_ann(X_tr, X_te, y_tr, y_te, num_classes, le):
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers

    logger.info("Training ANN …")
    model = keras.Sequential([
        layers.Input(shape=(X_tr.shape[1],)),
        layers.Dense(256, activation="relu"),
        layers.BatchNormalization(),
        layers.Dropout(0.3),
        layers.Dense(128, activation="relu"),
        layers.BatchNormalization(),
        layers.Dropout(0.3),
        layers.Dense(64, activation="relu"),
        layers.Dropout(0.2),
        layers.Dense(num_classes, activation="softmax"),
    ], name="ANN_ThreatDetector")
    model.compile(
        optimizer=keras.optimizers.Adam(1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    cbs = [
        keras.callbacks.EarlyStopping(patience=4, restore_best_weights=True),
        keras.callbacks.ReduceLROnPlateau(patience=2, factor=0.5, verbose=0),
    ]
    model.fit(X_tr, y_tr, validation_split=0.1, epochs=30,
              batch_size=512, callbacks=cbs, verbose=1)
    preds = np.argmax(model.predict(X_te, verbose=0), axis=1)
    logger.info("ANN Accuracy=%.4f  F1=%.4f",
                accuracy_score(y_te, preds),
                f1_score(y_te, preds, average="weighted"))
    settings.ANN_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    model.save(str(settings.ANN_MODEL_PATH))
    logger.info("Saved → %s", settings.ANN_MODEL_PATH)
    return model


# ── Step 5: Train LSTM ────────────────────────────────────────────────────────
def train_lstm(X_tr, X_te, y_tr, y_te, num_classes, le):
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers

    logger.info("Training LSTM …")
    Xtr3 = X_tr.reshape(X_tr.shape[0], 1, X_tr.shape[1])
    Xte3 = X_te.reshape(X_te.shape[0], 1, X_te.shape[1])

    model = keras.Sequential([
        layers.Input(shape=(1, X_tr.shape[1])),
        layers.LSTM(128, return_sequences=True),
        layers.Dropout(0.3),
        layers.LSTM(64),
        layers.Dropout(0.2),
        layers.Dense(64, activation="relu"),
        layers.Dense(num_classes, activation="softmax"),
    ], name="LSTM_ThreatDetector")
    model.compile(
        optimizer=keras.optimizers.Adam(1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    cbs = [
        keras.callbacks.EarlyStopping(patience=4, restore_best_weights=True),
        keras.callbacks.ReduceLROnPlateau(patience=2, factor=0.5, verbose=0),
    ]
    model.fit(Xtr3, y_tr, validation_split=0.1, epochs=20,
              batch_size=512, callbacks=cbs, verbose=1)
    preds = np.argmax(model.predict(Xte3, verbose=0), axis=1)
    logger.info("LSTM Accuracy=%.4f  F1=%.4f",
                accuracy_score(y_te, preds),
                f1_score(y_te, preds, average="weighted"))
    settings.LSTM_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    model.save(str(settings.LSTM_MODEL_PATH))
    logger.info("Saved → %s", settings.LSTM_MODEL_PATH)
    return model


# ── Step 6: Isolation Forest ──────────────────────────────────────────────────
def train_iso(X_tr):
    logger.info("Training Isolation Forest …")
    iso = IsolationForest(n_estimators=200, contamination=0.05,
                          n_jobs=-1, random_state=42)
    iso.fit(X_tr)
    joblib.dump(iso, settings.ISOLATION_FOREST_PATH)
    logger.info("Saved → %s", settings.ISOLATION_FOREST_PATH)
    return iso


# ── Step 7: Autoencoder ───────────────────────────────────────────────────────
def train_autoencoder(X_benign):
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers

    logger.info("Training Autoencoder on %d BENIGN samples …", len(X_benign))
    inp = layers.Input(shape=(X_benign.shape[1],))
    x = layers.Dense(128, activation="relu")(inp)
    x = layers.Dense(64,  activation="relu")(x)
    x = layers.Dense(32,  activation="relu")(x)
    x = layers.Dense(64,  activation="relu")(x)
    x = layers.Dense(128, activation="relu")(x)
    out = layers.Dense(X_benign.shape[1], activation="linear")(x)
    model = keras.Model(inp, out, name="Autoencoder")
    model.compile(optimizer="adam", loss="mse")

    cbs = [keras.callbacks.EarlyStopping(patience=4, restore_best_weights=True)]
    model.fit(X_benign, X_benign, epochs=20, batch_size=512,
              validation_split=0.1, callbacks=cbs, verbose=1)
    settings.AUTOENCODER_PATH.parent.mkdir(parents=True, exist_ok=True)
    model.save(str(settings.AUTOENCODER_PATH))
    logger.info("Saved → %s", settings.AUTOENCODER_PATH)
    return model


# ── Master pipeline ───────────────────────────────────────────────────────────
def train_all():
    print("\n" + "=" * 65)
    print("  FAST TRAINER  –  No Spark/Kafka required")
    print("  Training on all 8 CICIDS2017 CSV files")
    print("=" * 65 + "\n")

    # 1. Load
    df = load_dataset()

    # 2. Preprocess
    df, feature_cols = preprocess(df)

    # 3. Encode labels
    le = LabelEncoder()
    y  = le.fit_transform(df["Label"])
    X  = df[feature_cols].values.astype(np.float32)
    logger.info("Classes: %s", list(le.classes_))

    # 4. Scale
    scaler   = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # 5. Split
    X_tr, X_te, y_tr, y_te = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )
    logger.info("Train: %d  Test: %d", len(X_tr), len(X_te))

    # 6. Save preprocessing artefacts
    settings.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(scaler,       settings.SCALER_PATH)
    joblib.dump(le,           settings.LABEL_ENCODER_PATH)
    joblib.dump(feature_cols, settings.FEATURE_NAMES_PATH)
    logger.info("Scaler, encoder, feature names saved.")

    num_classes = len(le.classes_)

    # 7. Train models
    train_rf(X_tr, X_te, y_tr, y_te, le)
    train_ann(X_tr, X_te, y_tr, y_te, num_classes, le)
    train_lstm(X_tr, X_te, y_tr, y_te, num_classes, le)
    train_iso(X_tr)

    benign_idx = list(le.classes_).index("BENIGN") if "BENIGN" in le.classes_ else -1
    if benign_idx >= 0:
        X_benign = X_tr[y_tr == benign_idx]
        if len(X_benign) > 0:
            train_autoencoder(X_benign)

    print("\n" + "=" * 65)
    print("  ALL MODELS TRAINED AND SAVED!")
    print(f"  Location: {settings.MODEL_DIR}")
    print("=" * 65 + "\n")


if __name__ == "__main__":
    train_all()
