"""
ai_models/trainer.py
====================
Trains all 5 AI models on the CICIDS2017 dataset:
  1. Random Forest   – multi-class attack classifier
  2. ANN             – deep neural network classifier
  3. LSTM            – sequence-based threat detector
  4. Isolation Forest – zero-day anomaly detection
  5. Autoencoder     – reconstruction-based anomaly detection

Run:
    python -m backend.ai_models.trainer
"""
import logging
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import classification_report, accuracy_score, f1_score

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

from backend.core.config import settings
from backend.datasets.preprocessor import build_training_dataset

logger = logging.getLogger(__name__)


def _save_pkl(obj, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(obj, path)
    logger.info("Saved → %s", path)


# ── Random Forest ─────────────────────────────────────────────────────────────
def train_random_forest(X_tr, X_te, y_tr, y_te, le):
    logger.info("Training Random Forest …")
    rf = RandomForestClassifier(
        n_estimators=150, max_depth=25, min_samples_leaf=3,
        class_weight="balanced", n_jobs=-1, random_state=42,
    )
    rf.fit(X_tr, y_tr)
    preds = rf.predict(X_te)
    logger.info("RF  Acc=%.4f  F1=%.4f",
                accuracy_score(y_te, preds), f1_score(y_te, preds, average="weighted"))
    print("\n── Random Forest ──")
    print(classification_report(y_te, preds, target_names=le.classes_))
    _save_pkl(rf, settings.RF_MODEL_PATH)
    return rf


# ── ANN ───────────────────────────────────────────────────────────────────────
def _build_ann(input_dim: int, num_classes: int) -> keras.Model:
    model = keras.Sequential([
        layers.Input(shape=(input_dim,)),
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
    return model


def train_ann(X_tr, X_te, y_tr, y_te, num_classes, le):
    logger.info("Training ANN …")
    model = _build_ann(X_tr.shape[1], num_classes)
    cbs = [
        keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True),
        keras.callbacks.ReduceLROnPlateau(patience=3, factor=0.5),
    ]
    model.fit(X_tr, y_tr, validation_split=0.1, epochs=50,
              batch_size=512, callbacks=cbs, verbose=1)
    preds = np.argmax(model.predict(X_te, verbose=0), axis=1)
    logger.info("ANN Acc=%.4f  F1=%.4f",
                accuracy_score(y_te, preds), f1_score(y_te, preds, average="weighted"))
    print("\n── ANN ──")
    print(classification_report(y_te, preds, target_names=le.classes_))
    settings.ANN_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    model.save(str(settings.ANN_MODEL_PATH))
    logger.info("Saved → %s", settings.ANN_MODEL_PATH)
    return model


# ── LSTM ──────────────────────────────────────────────────────────────────────
def _build_lstm(features: int, num_classes: int) -> keras.Model:
    model = keras.Sequential([
        layers.Input(shape=(1, features)),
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
    return model


def train_lstm(X_tr, X_te, y_tr, y_te, num_classes, le):
    logger.info("Training LSTM …")
    Xtr3 = X_tr.reshape(X_tr.shape[0], 1, X_tr.shape[1])
    Xte3 = X_te.reshape(X_te.shape[0], 1, X_te.shape[1])
    model = _build_lstm(X_tr.shape[1], num_classes)
    cbs = [
        keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True),
        keras.callbacks.ReduceLROnPlateau(patience=3, factor=0.5),
    ]
    model.fit(Xtr3, y_tr, validation_split=0.1, epochs=30,
              batch_size=512, callbacks=cbs, verbose=1)
    preds = np.argmax(model.predict(Xte3, verbose=0), axis=1)
    logger.info("LSTM Acc=%.4f  F1=%.4f",
                accuracy_score(y_te, preds), f1_score(y_te, preds, average="weighted"))
    print("\n── LSTM ──")
    print(classification_report(y_te, preds, target_names=le.classes_))
    settings.LSTM_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    model.save(str(settings.LSTM_MODEL_PATH))
    logger.info("Saved → %s", settings.LSTM_MODEL_PATH)
    return model


# ── Isolation Forest ──────────────────────────────────────────────────────────
def train_isolation_forest(X_tr):
    logger.info("Training Isolation Forest …")
    iso = IsolationForest(n_estimators=200, contamination=0.05,
                          n_jobs=-1, random_state=42)
    iso.fit(X_tr)
    _save_pkl(iso, settings.ISOLATION_FOREST_PATH)
    return iso


# ── Autoencoder ───────────────────────────────────────────────────────────────
def _build_autoencoder(input_dim: int) -> keras.Model:
    inp = layers.Input(shape=(input_dim,))
    x = layers.Dense(128, activation="relu")(inp)
    x = layers.Dense(64,  activation="relu")(x)
    x = layers.Dense(32,  activation="relu")(x)   # bottleneck
    x = layers.Dense(64,  activation="relu")(x)
    x = layers.Dense(128, activation="relu")(x)
    out = layers.Dense(input_dim, activation="linear")(x)
    model = keras.Model(inp, out, name="Autoencoder")
    model.compile(optimizer="adam", loss="mse")
    return model


def train_autoencoder(X_benign):
    logger.info("Training Autoencoder on %d BENIGN samples …", len(X_benign))
    model = _build_autoencoder(X_benign.shape[1])
    cbs = [keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True)]
    model.fit(X_benign, X_benign, epochs=30, batch_size=512,
              validation_split=0.1, callbacks=cbs, verbose=1)
    settings.AUTOENCODER_PATH.parent.mkdir(parents=True, exist_ok=True)
    model.save(str(settings.AUTOENCODER_PATH))
    logger.info("Saved → %s", settings.AUTOENCODER_PATH)
    return model


# ── Master entry point ────────────────────────────────────────────────────────
def train_all():
    print("=" * 70)
    print("  Autonomous Self-Healing AI – Full Model Training Pipeline")
    print("=" * 70)

    # Step 1 – Spark preprocessing
    logger.info("[1/7] Loading & preprocessing via Spark …")
    df, feature_cols = build_training_dataset()

    # Step 2 – Encode labels
    logger.info("[2/7] Encoding labels …")
    le = LabelEncoder()
    y = le.fit_transform(df["Label"])
    X = df[feature_cols].values.astype(np.float32)
    logger.info("Classes: %s | Shape: X=%s", list(le.classes_), X.shape)

    # Step 3 – Scale
    logger.info("[3/7] Scaling features …")
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Step 4 – Split
    logger.info("[4/7] Train/test split (80/20 stratified) …")
    X_tr, X_te, y_tr, y_te = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )

    # Step 5 – Save artefacts
    logger.info("[5/7] Saving scaler, encoder, feature names …")
    _save_pkl(scaler,       settings.SCALER_PATH)
    _save_pkl(le,           settings.LABEL_ENCODER_PATH)
    _save_pkl(feature_cols, settings.FEATURE_NAMES_PATH)

    num_classes = len(le.classes_)

    # Step 6 – Train classifiers
    logger.info("[6/7] Training classifiers …")
    train_random_forest(X_tr, X_te, y_tr, y_te, le)
    train_ann(X_tr, X_te, y_tr, y_te, num_classes, le)
    train_lstm(X_tr, X_te, y_tr, y_te, num_classes, le)

    # Step 7 – Train anomaly detectors
    logger.info("[7/7] Training anomaly detectors …")
    train_isolation_forest(X_tr)
    benign_idx = list(le.classes_).index("BENIGN") if "BENIGN" in le.classes_ else -1
    if benign_idx >= 0:
        X_benign = X_tr[y_tr == benign_idx]
        if len(X_benign) > 0:
            train_autoencoder(X_benign)

    print("\n" + "=" * 70)
    print("  All models trained and saved successfully!")
    print("=" * 70)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    train_all()
