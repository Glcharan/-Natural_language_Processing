"""
core/config.py  –  Centralised configuration via environment variables / .env
"""
import os
from pathlib import Path
from typing import List

# Load .env file if present (before any os.getenv calls)
try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).resolve().parent.parent.parent / ".env"
    if _env_path.exists():
        load_dotenv(_env_path, override=False)
except ImportError:
    pass  # python-dotenv not installed; rely on system env vars

BASE_DIR = Path(__file__).resolve().parent.parent.parent


_INSECURE_DEFAULT_KEY = "CHANGE_ME_STRONG_SECRET_KEY_32CHARS"


class Settings:
    # ── App ──────────────────────────────────────────────────────────────
    APP_NAME: str = "Autonomous Self-Healing AI Cyber Defense System"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    SECRET_KEY: str = os.getenv("SECRET_KEY", _INSECURE_DEFAULT_KEY)
    ALGORITHM: str = "HS256"

    # Safe int parsing with fallback
    try:
        ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("TOKEN_EXPIRE", "60"))
    except (ValueError, TypeError):
        ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    def validate(self):
        """Warn loudly if running with insecure defaults."""
        import logging
        _log = logging.getLogger(__name__)
        if self.SECRET_KEY == _INSECURE_DEFAULT_KEY:
            _log.critical(
                "⚠️  SECRET_KEY is set to the insecure default value! "
                "Set a strong SECRET_KEY in your .env file before deploying to production."
            )
        if not self.DEBUG and self.SECRET_KEY == _INSECURE_DEFAULT_KEY:
            raise RuntimeError(
                "Cannot run in production (DEBUG=false) with the default SECRET_KEY. "
                "Set SECRET_KEY in your .env file."
            )

    # ── MongoDB ──────────────────────────────────────────────────────────
    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB: str = os.getenv("MONGO_DB", "cyberdefense")

    # ── Kafka ────────────────────────────────────────────────────────────
    KAFKA_BOOTSTRAP_SERVERS: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    KAFKA_TOPIC_PACKETS: str = "network-packets"
    KAFKA_TOPIC_ALERTS: str = "security-alerts"
    KAFKA_TOPIC_HEALING: str = "self-healing-actions"

    # ── Dataset ──────────────────────────────────────────────────────────
    DATA_DIR: Path = BASE_DIR / "MachineLearningCVE"
    DATASET_FILES: List[str] = [
        "Monday-WorkingHours.pcap_ISCX.csv",
        "Tuesday-WorkingHours.pcap_ISCX.csv",
        "Wednesday-workingHours.pcap_ISCX.csv",
        "Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv",
        "Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv",
        "Friday-WorkingHours-Morning.pcap_ISCX.csv",
        "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv",
        "Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv",
    ]

    # ── Model artefacts ──────────────────────────────────────────────────
    MODEL_DIR: Path = BASE_DIR / "backend" / "ai_models" / "saved"
    ANN_MODEL_PATH: Path = MODEL_DIR / "ann_model.h5"
    LSTM_MODEL_PATH: Path = MODEL_DIR / "lstm_model.h5"
    RF_MODEL_PATH: Path = MODEL_DIR / "rf_model.pkl"
    ISOLATION_FOREST_PATH: Path = MODEL_DIR / "isolation_forest.pkl"
    AUTOENCODER_PATH: Path = MODEL_DIR / "autoencoder.h5"
    SCALER_PATH: Path = MODEL_DIR / "scaler.pkl"
    LABEL_ENCODER_PATH: Path = MODEL_DIR / "label_encoder.pkl"
    FEATURE_NAMES_PATH: Path = MODEL_DIR / "feature_names.pkl"

    # ── Threat Intelligence ──────────────────────────────────────────────
    VIRUSTOTAL_API_KEY: str = os.getenv("VIRUSTOTAL_API_KEY", "")
    ABUSEIPDB_API_KEY: str = os.getenv("ABUSEIPDB_API_KEY", "")

    # ── Email ────────────────────────────────────────────────────────────
    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    ALERT_EMAIL_TO: str = os.getenv("ALERT_EMAIL_TO", "")

    # ── OpenAI-compatible AI Assistant ───────────────────────────────────
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")

    # ── Firewall ─────────────────────────────────────────────────────────
    FIREWALL_ENABLED: bool = os.getenv("FIREWALL_ENABLED", "false").lower() == "true"

    # ── Logging ──────────────────────────────────────────────────────────
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_DIR: Path = BASE_DIR / "logs"

    def ensure_dirs(self):
        for d in [self.MODEL_DIR, self.LOG_DIR, BASE_DIR / "data"]:
            d.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()
settings.validate()
