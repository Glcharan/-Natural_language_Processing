# Autonomous Self-Healing AI Cyber Defense System

> Enterprise-grade, real-time AI-powered network threat detection with automatic self-healing, built on CICIDS2017 dataset.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                     CICIDS2017 Dataset (8 CSV files)                │
└──────────────────────────────┬──────────────────────────────────────┘
                               │ Spark Preprocessing
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│              AI Model Training Pipeline                              │
│  Random Forest │ ANN │ LSTM │ Isolation Forest │ Autoencoder        │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
        ┌──────────────────────┼──────────────────────┐
        ▼                      ▼                      ▼
┌──────────────┐    ┌──────────────────┐    ┌──────────────────┐
│ Kafka        │    │  FastAPI Backend  │    │  React Frontend  │
│ Producer     │───▶│  + WebSockets     │◀───│  SOC Dashboard   │
│ (CSV stream) │    │  + REST API       │    │  (Vite+Tailwind) │
└──────────────┘    └────────┬─────────┘    └──────────────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
       ┌──────────┐  ┌──────────────┐  ┌──────────────┐
       │ MongoDB  │  │ Self-Healing │  │ Alerts       │
       │ Storage  │  │ Engine       │  │ Telegram/    │
       └──────────┘  │ (IP Block)   │  │ Email        │
                     └──────────────┘  └──────────────┘
```

---

## Tech Stack

| Layer       | Technology                                      |
|-------------|------------------------------------------------|
| Frontend    | React 18, Vite, TailwindCSS, Framer Motion, Recharts |
| Backend     | FastAPI, Python 3.11, WebSockets               |
| Big Data    | Apache Spark 3.5, PySpark, Kafka               |
| AI/ML       | TensorFlow, scikit-learn, SHAP                 |
| Database    | MongoDB (Motor async driver)                   |
| Auth        | JWT, bcrypt, RBAC (admin/analyst/viewer)       |
| Deployment  | Docker, Docker Compose                         |

---

## AI Models

| Model            | Type              | Purpose                          |
|------------------|-------------------|----------------------------------|
| Random Forest    | Multi-class       | Attack classification            |
| ANN              | Deep Neural Net   | Threat detection                 |
| LSTM             | Sequence model    | Temporal pattern analysis        |
| Isolation Forest | Anomaly detection | Zero-day attack detection        |
| Autoencoder      | Reconstruction    | Unknown anomaly detection        |

**Ensemble voting**: Final prediction = majority vote of RF + ANN + LSTM

---

## Attack Classes Detected

- BENIGN (normal traffic)
- DDoS / DoS (Hulk, GoldenEye, Slowloris, Slowhttptest)
- PortScan
- BruteForce (FTP-Patator, SSH-Patator)
- WebAttack (SQL Injection, XSS, Brute Force)
- Infiltration
- Botnet
- Heartbleed

---

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- Java 11+ (for Spark)
- Docker & Docker Compose (for full deployment)

### Option A – Docker (Recommended)

```bash
# 1. Clone and enter project
cd Self-Healing-AI-for-Network-Security-main

# 2. Copy environment config
cp .env.example .env
# Edit .env with your API keys

# 3. Train models first (required before starting services)
pip install -r requirements.txt
python -m backend.ai_models.trainer

# 4. Start all services
docker-compose up -d

# Access:
#   Frontend:  http://localhost
#   API Docs:  http://localhost:8000/api/docs
#   Login:     admin / Admin@123
```

### Option B – Manual Development Setup

```bash
# ── Backend ──────────────────────────────────────────────────────────
pip install -r requirements.txt

# Train all AI models (takes 10-30 min depending on hardware)
python -m backend.ai_models.trainer

# Start FastAPI
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

# ── Frontend ─────────────────────────────────────────────────────────
cd frontend
npm install
npm run dev
# → http://localhost:5173

# ── Kafka (optional, for streaming) ──────────────────────────────────
# Start Kafka broker, then:
python -m backend.kafka.producer          # stream dataset to Kafka
python -m backend.spark.consumer          # process stream with Spark
```

---

## Dashboard Pages

| Page              | Description                                      |
|-------------------|--------------------------------------------------|
| Overview          | KPI cards, traffic timeline, attack distribution |
| Live Traffic      | Real-time WebSocket packet feed                  |
| Threat Monitor    | All predictions with ensemble model breakdown    |
| Attack Analytics  | Bar/radar/scatter charts, severity distribution  |
| AI Insights       | SHAP explainability, run custom predictions      |
| Logs              | Combined system log stream with export           |
| Alerts            | Security alerts + AI incident report generation  |
| Firewall Actions  | Blocked IPs, healing actions, manual IP block    |
| Threat Intelligence | VirusTotal + AbuseIPDB IP reputation lookup    |
| System Health     | CPU/memory/disk gauges, service status           |
| AI Assistant      | Chat with AI security assistant                  |

---

## API Endpoints

```
POST   /api/auth/login              – JWT login
POST   /api/auth/register           – Register user
GET    /api/auth/me                 – Current user

GET    /api/dashboard/stats         – KPI statistics
GET    /api/dashboard/traffic-timeline – Hourly traffic
GET    /api/dashboard/system-health – Server metrics

GET    /api/threats/predictions     – All predictions
GET    /api/threats/alerts          – Security alerts
POST   /api/threats/predict         – Run AI inference
POST   /api/threats/explain         – SHAP explanation

GET    /api/firewall/blocked-ips    – Blocked IP list
POST   /api/firewall/block-ip       – Block an IP
DELETE /api/firewall/unblock-ip/{ip}– Unblock an IP
GET    /api/firewall/healing-actions– Healing log

GET    /api/intel/check-ip/{ip}     – Threat intel lookup
POST   /api/assistant/chat          – AI assistant chat
POST   /api/assistant/incident-report – Generate report
GET    /api/logs/                   – System logs

WS     /ws/live                     – Live data stream
WS     /ws/alerts                   – Alert stream
```

---

## Environment Variables

See `.env.example` for all configuration options:

- `MONGO_URI` – MongoDB connection string
- `KAFKA_BOOTSTRAP_SERVERS` – Kafka broker address
- `VIRUSTOTAL_API_KEY` – VirusTotal API key
- `ABUSEIPDB_API_KEY` – AbuseIPDB API key
- `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` – Telegram alerts
- `SMTP_*` / `ALERT_EMAIL_TO` – Email alerts
- `OPENAI_API_KEY` – AI assistant (OpenAI-compatible)
- `FIREWALL_ENABLED` – Enable real iptables/Windows Firewall actions
- `SECRET_KEY` – JWT signing secret (change in production!)

---

## Project Structure

```
├── backend/
│   ├── ai_models/          # Model training + inference + SHAP
│   ├── api/routes/         # FastAPI route handlers
│   ├── auth/               # JWT + RBAC dependencies
│   ├── alerts/             # Telegram + Email alert manager
│   ├── core/               # Config, logging, security
│   ├── database/           # MongoDB Motor client
│   ├── datasets/           # Spark preprocessing pipeline
│   ├── kafka/              # Kafka producer (dataset streamer)
│   ├── services/           # Healing engine, threat intel, AI assistant
│   ├── spark/              # Spark Structured Streaming consumer
│   ├── websocket/          # WebSocket connection manager
│   └── main.py             # FastAPI app entry point
├── frontend/
│   └── src/
│       ├── animations/     # Particle background
│       ├── components/     # Reusable UI components
│       ├── context/        # Auth context
│       ├── hooks/          # Data fetching hooks
│       ├── layouts/        # Dashboard layout
│       ├── pages/          # All 11 dashboard pages
│       ├── services/       # Axios API client
│       ├── websocket/      # WebSocket hook
│       └── App.jsx         # Router + auth guard
├── MachineLearningCVE/     # CICIDS2017 dataset files
├── docker-compose.yml
├── Dockerfile.backend
├── Dockerfile.frontend
├── requirements.txt
└── .env.example
```

---

## Default Credentials

| Username | Password   | Role    |
|----------|------------|---------|
| admin    | Admin@123  | admin   |

Change immediately in production via the API or MongoDB.

---

## License

MIT License – see LICENSE file.
