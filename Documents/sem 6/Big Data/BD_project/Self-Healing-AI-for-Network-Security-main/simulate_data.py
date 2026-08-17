"""
simulate_data.py
================
Fast batch simulator — reads CICIDS2017 CSVs, runs batch AI inference
(500 rows at a time), writes results to MongoDB continuously.
Dashboard shows live data immediately.

Run:  py simulate_data.py
"""
import sys, os, time, random, warnings
sys.path.insert(0, '.')
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
import joblib
from datetime import datetime, timezone, timedelta
from pymongo import MongoClient, UpdateOne
from pathlib import Path

from backend.core.config import settings

BATCH_SIZE = 500   # rows per inference batch — fast

# ── Load models ───────────────────────────────────────────────────────────────
print("=" * 55)
print("  CyberDefense Data Simulator")
print("=" * 55)
print("\nLoading models …", flush=True)

rf      = joblib.load(settings.RF_MODEL_PATH)
iso     = joblib.load(settings.ISOLATION_FOREST_PATH)
scaler  = joblib.load(settings.SCALER_PATH)
le      = joblib.load(settings.LABEL_ENCODER_PATH)
features= joblib.load(settings.FEATURE_NAMES_PATH)

import tensorflow as tf
tf.get_logger().setLevel('ERROR')
ann  = tf.keras.models.load_model(str(settings.ANN_MODEL_PATH),  compile=False)
lstm = tf.keras.models.load_model(str(settings.LSTM_MODEL_PATH), compile=False)
ae   = tf.keras.models.load_model(str(settings.AUTOENCODER_PATH),compile=False)

print(f"  Classes: {list(le.classes_)}")
print(f"  Features: {len(features)}")
print(f"  Batch size: {BATCH_SIZE} rows\n")

# ── MongoDB ───────────────────────────────────────────────────────────────────
client = MongoClient(settings.MONGO_URI)
db     = client[settings.MONGO_DB]

SEVERITY = {
    "BENIGN":"INFO","DDoS":"CRITICAL","DoS":"CRITICAL",
    "Heartbleed":"CRITICAL","Infiltration":"CRITICAL",
    "WebAttack":"HIGH","PortScan":"HIGH",
    "BruteForce":"HIGH","Botnet":"HIGH",
}
HEALING = {
    "DDoS":        ["block_ip","rate_limit"],
    "DoS":         ["block_ip","rate_limit"],
    "PortScan":    ["block_ip"],
    "BruteForce":  ["block_ip"],
    "WebAttack":   ["block_ip","log_incident"],
    "Infiltration":["block_ip","quarantine","log_incident"],
    "Botnet":      ["block_ip","quarantine"],
    "Heartbleed":  ["block_ip","log_incident"],
}
LABEL_MAP = {
    "benign":"BENIGN","ddos":"DDoS","dos hulk":"DoS","dos goldeneye":"DoS",
    "dos slowloris":"DoS","dos slowhttptest":"DoS","heartbleed":"Heartbleed",
    "portscan":"PortScan","ftp-patator":"BruteForce","ssh-patator":"BruteForce",
    "bot":"Botnet","infiltration":"Infiltration",
    "web attack \x96 brute force":"WebAttack","web attack \x96 xss":"WebAttack",
    "web attack \x96 sql injection":"WebAttack",
    "web attack - brute force":"WebAttack","web attack - xss":"WebAttack",
    "web attack - sql injection":"WebAttack",
    "web attack \u2013 brute force":"WebAttack",
    "web attack \u2013 xss":"WebAttack",
    "web attack \u2013 sql injection":"WebAttack",
}

def rnd_ip():
    return f"{random.randint(1,223)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"

def batch_predict(X_raw: np.ndarray):
    """Run all 5 models on a batch. Returns labels, confidences, anomaly flags."""
    X = scaler.transform(X_raw)

    # RF
    rf_proba = rf.predict_proba(X)
    rf_idx   = np.argmax(rf_proba, axis=1)
    rf_lbls  = le.inverse_transform(rf_idx)
    rf_confs = rf_proba[np.arange(len(rf_proba)), rf_idx]

    # ANN
    ann_proba = ann.predict(X, verbose=0, batch_size=512)
    ann_lbls  = le.inverse_transform(np.argmax(ann_proba, axis=1))

    # LSTM
    lstm_proba = lstm.predict(X.reshape(-1, 1, X.shape[1]), verbose=0, batch_size=512)
    lstm_lbls  = le.inverse_transform(np.argmax(lstm_proba, axis=1))

    # Ensemble majority vote
    ensemble = []
    for r, a, l in zip(rf_lbls, ann_lbls, lstm_lbls):
        votes = [r, a, l]
        ensemble.append(max(set(votes), key=votes.count))

    # Isolation Forest
    iso_flags = iso.predict(X) == -1

    # Autoencoder
    ae_rec  = ae.predict(X, verbose=0, batch_size=512)
    ae_errs = np.mean((X - ae_rec) ** 2, axis=1)
    ae_flags = ae_errs > 0.5

    is_anomaly = iso_flags | ae_flags

    return ensemble, rf_confs.tolist(), is_anomaly.tolist(), ae_errs.tolist(), \
           rf_lbls.tolist(), ann_lbls.tolist(), lstm_lbls.tolist()

def process_file(path: Path, total: int) -> int:
    print(f"\n  Streaming {path.name} …")
    df = pd.read_csv(path, low_memory=False, encoding="utf-8", on_bad_lines="skip")
    df.columns = df.columns.str.strip()
    df["Label"] = df["Label"].str.strip().str.lower().map(LABEL_MAP)
    df = df[df["Label"].notna()].copy()

    avail = [c for c in features if c in df.columns]
    df[avail] = df[avail].apply(pd.to_numeric, errors="coerce").fillna(0)
    df.replace([np.inf, -np.inf], 0, inplace=True)

    # Process in batches
    for start in range(0, len(df), BATCH_SIZE):
        chunk = df.iloc[start:start + BATCH_SIZE]
        X_raw = chunk[avail].values.astype(np.float32)
        X_raw = np.nan_to_num(X_raw, nan=0.0, posinf=0.0, neginf=0.0)

        try:
            labels, confs, anomalies, ae_errs, rf_l, ann_l, lstm_l = batch_predict(X_raw)
        except Exception as e:
            print(f"    Batch error: {e}")
            continue

        pred_docs  = []
        alert_docs = []
        heal_docs  = []
        block_ops  = []

        # Spread timestamps over last 24h for realistic timeline charts
        base_ts = datetime.now(timezone.utc) - timedelta(hours=24)

        for i, (label, conf, anom, ae_err, rf, ann_lbl, lstm_lbl) in enumerate(
            zip(labels, confs, anomalies, ae_errs, rf_l, ann_l, lstm_l)
        ):
            src = rnd_ip()
            dst = f"192.168.{random.randint(1,5)}.{random.randint(1,254)}"
            # Spread timestamps realistically
            offset = timedelta(seconds=random.uniform(0, 86400))
            ts = (base_ts + offset).isoformat()
            sev = SEVERITY.get(label, "MEDIUM")

            pred_docs.append({
                "timestamp": ts, "source_ip": src, "dest_ip": dst,
                "label": label, "confidence": float(conf),
                "is_anomaly": bool(anom), "severity": sev,
                "rf_label": rf, "ann_label": ann_lbl, "lstm_label": lstm_lbl,
                "anomaly_score": float(ae_err),
            })

            if label != "BENIGN":
                alert_docs.append({
                    "timestamp": ts, "source_ip": src, "dest_ip": dst,
                    "attack_type": label, "severity": sev,
                    "confidence": float(conf), "is_anomaly": bool(anom),
                })
                for action in HEALING.get(label, ["log_incident"]):
                    heal_docs.append({
                        "timestamp": ts, "action": action,
                        "source_ip": src, "attack_type": label,
                        "severity": sev, "status": "executed",
                        "detail": f"{action} applied to {src}",
                    })
                    if action == "block_ip":
                        block_ops.append(UpdateOne(
                            {"ip": src},
                            {"$set": {"ip": src, "blocked_at": ts, "reason": label}},
                            upsert=True,
                        ))

        # Bulk insert
        if pred_docs:  db["predictions"].insert_many(pred_docs)
        if alert_docs: db["alerts"].insert_many(alert_docs)
        if heal_docs:  db["healing_actions"].insert_many(heal_docs)
        if block_ops:  db["blocked_ips"].bulk_write(block_ops)

        total += len(pred_docs)
        attacks = sum(1 for l in labels if l != "BENIGN")
        print(f"    +{len(pred_docs)} records ({attacks} attacks) | Total: {total:,}", flush=True)

    return total

# ── Main loop ─────────────────────────────────────────────────────────────────
print("Starting — data will appear in dashboard immediately\n")
total = 0
loop  = 0

while True:
    loop += 1
    print(f"\n{'='*55}")
    print(f"  Pass {loop} through all 8 CSV files")
    print(f"{'='*55}")

    for fname in settings.DATASET_FILES:
        path = settings.DATA_DIR / fname
        if not path.exists():
            print(f"  SKIP: {fname}")
            continue
        total = process_file(path, total)

    print(f"\n  Pass {loop} complete. Total records in MongoDB: {total:,}")
    print(f"  Dashboard at http://localhost:5173 — refresh to see data!")

    # Check MongoDB counts
    print(f"\n  MongoDB counts:")
    print(f"    predictions:    {db['predictions'].count_documents({}):,}")
    print(f"    alerts:         {db['alerts'].count_documents({}):,}")
    print(f"    healing_actions:{db['healing_actions'].count_documents({}):,}")
    print(f"    blocked_ips:    {db['blocked_ips'].count_documents({}):,}")

    time.sleep(3)
