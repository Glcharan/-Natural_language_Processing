"""
quick_train.py
==============
Fast model training directly from CICIDS2017 CSVs using pandas + sklearn.
No Spark required. Trains in ~3-5 minutes.

Run:  py quick_train.py
"""
import sys, os
sys.path.insert(0, '.')
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'

import warnings
warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

from backend.core.config import settings

# ── Feature columns ───────────────────────────────────────────────────────────
FEATURES = [
    "Destination Port", "Flow Duration", "Total Fwd Packets",
    "Total Backward Packets", "Total Length of Fwd Packets",
    "Total Length of Bwd Packets", "Fwd Packet Length Max",
    "Fwd Packet Length Mean", "Bwd Packet Length Max", "Bwd Packet Length Mean",
    "Flow Bytes/s", "Flow Packets/s", "Flow IAT Mean", "Flow IAT Std",
    "Fwd IAT Total", "Bwd IAT Total", "Fwd Packets/s", "Bwd Packets/s",
    "Min Packet Length", "Max Packet Length", "Packet Length Mean",
    "Packet Length Std", "Packet Length Variance", "FIN Flag Count",
    "SYN Flag Count", "RST Flag Count", "PSH Flag Count", "ACK Flag Count",
    "Down/Up Ratio", "Average Packet Size", "Avg Fwd Segment Size",
    "Avg Bwd Segment Size", "Subflow Fwd Packets", "Subflow Fwd Bytes",
    "Subflow Bwd Packets", "Subflow Bwd Bytes", "Init_Win_bytes_forward",
    "Init_Win_bytes_backward", "act_data_pkt_fwd", "min_seg_size_forward",
    "Active Mean", "Active Std", "Idle Mean", "Idle Std",
]

LABEL_MAP = {
    "benign": "BENIGN", "ddos": "DDoS",
    "dos hulk": "DoS", "dos goldeneye": "DoS",
    "dos slowloris": "DoS", "dos slowhttptest": "DoS",
    "heartbleed": "Heartbleed", "portscan": "PortScan",
    "ftp-patator": "BruteForce", "ssh-patator": "BruteForce",
    "bot": "Botnet", "infiltration": "Infiltration",
    "web attack \x96 brute force": "WebAttack",
    "web attack \x96 xss": "WebAttack",
    "web attack \x96 sql injection": "WebAttack",
    "web attack - brute force": "WebAttack",
    "web attack - xss": "WebAttack",
    "web attack - sql injection": "WebAttack",
    "web attack \u2013 brute force": "WebAttack",
    "web attack \u2013 xss": "WebAttack",
    "web attack \u2013 sql injection": "WebAttack",
}

MAX_PER_CLASS = 15000   # rows per class — fast but representative


def load_data():
    print("\n[1/5] Loading CSV files …")
    frames = []
    for fname in settings.DATASET_FILES:
        path = settings.DATA_DIR / fname
        if not path.exists():
            print(f"  SKIP (not found): {fname}")
            continue
        print(f"  Reading {fname} …", end=" ", flush=True)
        df = pd.read_csv(path, low_memory=False, encoding="utf-8",
                         on_bad_lines="skip")
        df.columns = df.columns.str.strip()
        # Normalise label
        df["Label"] = df["Label"].str.strip().str.lower().map(LABEL_MAP)
        df = df[df["Label"].notna()]
        frames.append(df)
        print(f"{len(df):,} rows  labels: {df['Label'].unique().tolist()}")

    combined = pd.concat(frames, ignore_index=True)
    print(f"\n  Total: {len(combined):,} rows")
    return combined


def preprocess(df):
    print("\n[2/5] Preprocessing …")
    # Keep only available features
    avail = [c for c in FEATURES if c in df.columns]
    print(f"  Using {len(avail)} features")

    df = df[avail + ["Label"]].copy()
    df[avail] = df[avail].apply(pd.to_numeric, errors="coerce")
    df.replace([np.inf, -np.inf], np.nan, inplace=True)
    df.dropna(inplace=True)

    # Balance classes
    print("  Balancing classes …")
    parts = []
    for lbl, grp in df.groupby("Label"):
        n = min(len(grp), MAX_PER_CLASS)
        parts.append(grp.sample(n=n, random_state=42))
        print(f"    {lbl:<20} {n:>6,} rows")
    df = pd.concat(parts, ignore_index=True).sample(frac=1, random_state=42)

    X = df[avail].values.astype(np.float32)
    y_raw = df["Label"].values
    return X, y_raw, avail


def train(X, y_raw, avail):
    print("\n[3/5] Encoding & scaling …")
    le = LabelEncoder()
    y  = le.fit_transform(y_raw)
    print(f"  Classes: {list(le.classes_)}")

    scaler   = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    X_tr, X_te, y_tr, y_te = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"  Train: {len(X_tr):,}  Test: {len(X_te):,}")

    # ── Random Forest ─────────────────────────────────────────────────────
    print("\n[4/5] Training Random Forest …")
    rf = RandomForestClassifier(
        n_estimators=100, max_depth=20, min_samples_leaf=3,
        class_weight="balanced", n_jobs=-1, random_state=42,
    )
    rf.fit(X_tr, y_tr)
    preds = rf.predict(X_te)
    acc   = accuracy_score(y_te, preds)
    print(f"  Accuracy: {acc:.4f}")
    print(classification_report(y_te, preds, target_names=le.classes_))

    # ── ANN ───────────────────────────────────────────────────────────────
    print("[4/5] Training ANN …")
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers

    num_classes = len(le.classes_)
    ann = keras.Sequential([
        layers.Input(shape=(X_tr.shape[1],)),
        layers.Dense(256, activation="relu"),
        layers.BatchNormalization(), layers.Dropout(0.3),
        layers.Dense(128, activation="relu"),
        layers.BatchNormalization(), layers.Dropout(0.3),
        layers.Dense(64,  activation="relu"),
        layers.Dense(num_classes, activation="softmax"),
    ], name="ANN")
    ann.compile(optimizer="adam", loss="sparse_categorical_crossentropy",
                metrics=["accuracy"])
    ann.fit(X_tr, y_tr, epochs=20, batch_size=512,
            validation_split=0.1, verbose=1,
            callbacks=[keras.callbacks.EarlyStopping(patience=4,
                        restore_best_weights=True)])
    ann_preds = np.argmax(ann.predict(X_te, verbose=0), axis=1)
    print(f"  ANN Accuracy: {accuracy_score(y_te, ann_preds):.4f}")

    # ── LSTM ──────────────────────────────────────────────────────────────
    print("[4/5] Training LSTM …")
    lstm = keras.Sequential([
        layers.Input(shape=(1, X_tr.shape[1])),
        layers.LSTM(64, return_sequences=False),
        layers.Dropout(0.2),
        layers.Dense(64, activation="relu"),
        layers.Dense(num_classes, activation="softmax"),
    ], name="LSTM")
    lstm.compile(optimizer="adam", loss="sparse_categorical_crossentropy",
                 metrics=["accuracy"])
    lstm.fit(X_tr.reshape(-1, 1, X_tr.shape[1]), y_tr,
             epochs=15, batch_size=512, validation_split=0.1, verbose=1,
             callbacks=[keras.callbacks.EarlyStopping(patience=4,
                         restore_best_weights=True)])

    # ── Isolation Forest ──────────────────────────────────────────────────
    print("[4/5] Training Isolation Forest …")
    iso = IsolationForest(n_estimators=100, contamination=0.05,
                          n_jobs=-1, random_state=42)
    iso.fit(X_tr)

    # ── Autoencoder ───────────────────────────────────────────────────────
    print("[4/5] Training Autoencoder …")
    benign_mask = y_tr == list(le.classes_).index("BENIGN")
    X_benign    = X_tr[benign_mask]
    ae_inp = layers.Input(shape=(X_tr.shape[1],))
    x = layers.Dense(128, activation="relu")(ae_inp)
    x = layers.Dense(64,  activation="relu")(x)
    x = layers.Dense(32,  activation="relu")(x)
    x = layers.Dense(64,  activation="relu")(x)
    x = layers.Dense(128, activation="relu")(x)
    ae_out = layers.Dense(X_tr.shape[1], activation="linear")(x)
    ae = keras.Model(ae_inp, ae_out, name="Autoencoder")
    ae.compile(optimizer="adam", loss="mse")
    ae.fit(X_benign, X_benign, epochs=20, batch_size=512,
           validation_split=0.1, verbose=1,
           callbacks=[keras.callbacks.EarlyStopping(patience=4,
                       restore_best_weights=True)])

    return rf, ann, lstm, iso, ae, scaler, le, avail


def save_all(rf, ann, lstm, iso, ae, scaler, le, avail):
    print("\n[5/5] Saving models …")
    settings.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(rf,    settings.RF_MODEL_PATH);          print(f"  Saved rf_model.pkl")
    joblib.dump(iso,   settings.ISOLATION_FOREST_PATH);  print(f"  Saved isolation_forest.pkl")
    joblib.dump(scaler,settings.SCALER_PATH);            print(f"  Saved scaler.pkl")
    joblib.dump(le,    settings.LABEL_ENCODER_PATH);     print(f"  Saved label_encoder.pkl")
    joblib.dump(avail, settings.FEATURE_NAMES_PATH);     print(f"  Saved feature_names.pkl")
    ann.save(str(settings.ANN_MODEL_PATH));              print(f"  Saved ann_model.h5")
    lstm.save(str(settings.LSTM_MODEL_PATH));            print(f"  Saved lstm_model.h5")
    ae.save(str(settings.AUTOENCODER_PATH));             print(f"  Saved autoencoder.h5")
    print("\n  ALL MODELS SAVED SUCCESSFULLY!")


if __name__ == "__main__":
    print("=" * 60)
    print("  Quick Model Trainer — CICIDS2017 Dataset")
    print("=" * 60)
    df          = load_data()
    X, y_raw, avail = preprocess(df)
    rf, ann, lstm, iso, ae, scaler, le, avail = train(X, y_raw, avail)
    save_all(rf, ann, lstm, iso, ae, scaler, le, avail)
    print("\n  Run simulator next:  py simulate_data.py")
    print("=" * 60)
