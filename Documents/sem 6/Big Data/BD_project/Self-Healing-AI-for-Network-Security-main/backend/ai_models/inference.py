"""
ai_models/inference.py
======================
Loads all trained models once at startup and exposes a unified
predict() function used by the Kafka consumer and REST API.
"""
import logging
import numpy as np
import joblib
from typing import Dict, Any, List
from pathlib import Path

from backend.core.config import settings

logger = logging.getLogger(__name__)

# ── Lazy-loaded model registry ────────────────────────────────────────────────
_models: Dict[str, Any] = {}


def _load_models():
    """Load all model artefacts from disk (called once)."""
    global _models
    if _models:
        return  # already loaded

    import tensorflow as tf

    def _load_pkl(path: Path, name: str):
        if path.exists():
            _models[name] = joblib.load(path)
            logger.info("Loaded %s from %s", name, path)
        else:
            logger.warning("Model not found: %s  (run trainer.py first)", path)

    def _load_keras(path: Path, name: str):
        if path.exists():
            _models[name] = tf.keras.models.load_model(str(path))
            logger.info("Loaded %s from %s", name, path)
        else:
            logger.warning("Model not found: %s  (run trainer.py first)", path)

    _load_pkl(settings.RF_MODEL_PATH,          "rf")
    _load_pkl(settings.ISOLATION_FOREST_PATH,  "iso_forest")
    _load_pkl(settings.SCALER_PATH,            "scaler")
    _load_pkl(settings.LABEL_ENCODER_PATH,     "label_encoder")
    _load_pkl(settings.FEATURE_NAMES_PATH,     "feature_names")
    _load_keras(settings.ANN_MODEL_PATH,       "ann")
    _load_keras(settings.LSTM_MODEL_PATH,      "lstm")
    _load_keras(settings.AUTOENCODER_PATH,     "autoencoder")


def models_ready() -> bool:
    _load_models()
    return "rf" in _models and "scaler" in _models


def _prepare_features(record: Dict[str, Any]) -> np.ndarray:
    """Extract and scale feature vector from a raw record dict."""
    feature_names: List[str] = _models.get("feature_names", [])
    scaler = _models["scaler"]
    vec = np.array(
        [float(record.get(f, 0) or 0) for f in feature_names],
        dtype=np.float32,
    ).reshape(1, -1)
    # Replace inf/nan
    vec = np.nan_to_num(vec, nan=0.0, posinf=0.0, neginf=0.0)
    return scaler.transform(vec)


def predict(record: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run ensemble inference on a single network flow record.

    Returns a dict with:
      label          – predicted attack class
      confidence     – probability of top class (RF)
      is_anomaly     – True if Isolation Forest or Autoencoder flags it
      anomaly_score  – reconstruction error (autoencoder)
      rf_proba       – full probability vector (RF)
      ann_label      – ANN prediction
      lstm_label     – LSTM prediction
      ensemble_label – majority-vote label
    """
    _load_models()

    if "scaler" not in _models:
        return {"label": "UNKNOWN", "confidence": 0.0, "is_anomaly": False,
                "anomaly_score": 0.0, "error": "Models not loaded"}

    le = _models["label_encoder"]
    X = _prepare_features(record)

    # ── Random Forest ─────────────────────────────────────────────────────
    rf_proba = _models["rf"].predict_proba(X)[0]
    rf_idx   = int(np.argmax(rf_proba))
    rf_label = le.inverse_transform([rf_idx])[0]
    rf_conf  = float(rf_proba[rf_idx])

    # ── ANN ───────────────────────────────────────────────────────────────
    ann_label = rf_label  # fallback
    if "ann" in _models:
        ann_proba = _models["ann"].predict(X, verbose=0)[0]
        ann_idx   = int(np.argmax(ann_proba))
        ann_label = le.inverse_transform([ann_idx])[0]

    # ── LSTM ──────────────────────────────────────────────────────────────
    lstm_label = rf_label  # fallback
    if "lstm" in _models:
        X3 = X.reshape(1, 1, X.shape[1])
        lstm_proba = _models["lstm"].predict(X3, verbose=0)[0]
        lstm_idx   = int(np.argmax(lstm_proba))
        lstm_label = le.inverse_transform([lstm_idx])[0]

    # ── Ensemble majority vote ────────────────────────────────────────────
    votes = [rf_label, ann_label, lstm_label]
    ensemble_label = max(set(votes), key=votes.count)

    # ── Isolation Forest anomaly ──────────────────────────────────────────
    iso_score  = float(_models["iso_forest"].decision_function(X)[0]) if "iso_forest" in _models else 0.0
    iso_anomaly = bool(_models["iso_forest"].predict(X)[0] == -1) if "iso_forest" in _models else False

    # ── Autoencoder anomaly ───────────────────────────────────────────────
    ae_error   = 0.0
    ae_anomaly = False
    if "autoencoder" in _models:
        X_rec    = _models["autoencoder"].predict(X, verbose=0)
        ae_error = float(np.mean((X - X_rec) ** 2))
        ae_anomaly = ae_error > 0.5   # threshold tuned on BENIGN reconstruction error

    is_anomaly = iso_anomaly or ae_anomaly

    return {
        "label":          ensemble_label,
        "confidence":     rf_conf,
        "is_anomaly":     is_anomaly,
        "anomaly_score":  ae_error,
        "iso_score":      iso_score,
        "rf_label":       rf_label,
        "ann_label":      ann_label,
        "lstm_label":     lstm_label,
        "ensemble_label": ensemble_label,
        "rf_proba":       {le.classes_[i]: float(p) for i, p in enumerate(rf_proba)},
    }


def get_shap_values(record: Dict[str, Any]) -> Dict[str, float]:
    """Compute SHAP feature importance for a single record using the RF model."""
    try:
        import shap
        _load_models()
        feature_names: List[str] = _models.get("feature_names", [])
        X = _prepare_features(record)
        explainer = shap.TreeExplainer(_models["rf"])
        shap_vals  = explainer.shap_values(X)

        # For multi-class, pick the class with highest RF probability
        rf_proba  = _models["rf"].predict_proba(X)[0]
        top_class = int(np.argmax(rf_proba))

        # shap_vals can be:
        #   list of arrays  → [n_classes] each (n_samples, n_features)
        #   3-D ndarray     → (n_samples, n_features, n_classes)
        if isinstance(shap_vals, list):
            # Old shap / sklearn multi-class: list[class] → (samples, features)
            vals = shap_vals[top_class][0]
        elif shap_vals.ndim == 3:
            # New shap: (samples, features, classes)
            vals = shap_vals[0, :, top_class]
        else:
            # Binary or single-output: (samples, features)
            vals = shap_vals[0]

        return {feature_names[i]: float(vals[i]) for i in range(len(feature_names))}
    except Exception as e:
        logger.error("SHAP computation failed: %s", e)
        return {}
