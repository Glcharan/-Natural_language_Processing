"""
services/live_simulator.py
==========================
Background task that continuously inserts simulated network packet
predictions into MongoDB so the live WebSocket feed has real data.

Collections are capped to stay bounded. A 'counters' document tracks
ever-increasing totals so the dashboard shows realistic growing numbers.
"""
import asyncio
import logging
import random
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

# ── Attack class distribution (approx. CICIDS-2017 proportions) ──────────────
_ATTACK_CLASSES = [
    ("BENIGN",                   0.95),
    ("DoS Hulk",                 0.012),
    ("PortScan",                 0.010),
    ("DDoS",                     0.008),
    ("DoS GoldenEye",            0.004),
    ("FTP-Patator",              0.003),
    ("SSH-Patator",              0.003),
    ("DoS slowloris",            0.003),
    ("DoS Slowhttptest",         0.002),
    ("Bot",                      0.002),
    ("Web Attack Brute Force",   0.001),
    ("Web Attack XSS",           0.001),
    ("Infiltration",             0.0005),
    ("Web Attack Sql Injection", 0.0003),
    ("Heartbleed",               0.0002),
]
_LABELS  = [c[0] for c in _ATTACK_CLASSES]
_WEIGHTS = [c[1] for c in _ATTACK_CLASSES]

_SEVERITY_MAP = {
    "BENIGN":                    "INFO",
    "DoS Hulk":                  "HIGH",
    "PortScan":                  "MEDIUM",
    "DDoS":                      "CRITICAL",
    "DoS GoldenEye":             "HIGH",
    "FTP-Patator":               "MEDIUM",
    "SSH-Patator":               "MEDIUM",
    "DoS slowloris":             "HIGH",
    "DoS Slowhttptest":          "HIGH",
    "Bot":                       "HIGH",
    "Web Attack Brute Force":    "HIGH",
    "Web Attack XSS":            "MEDIUM",
    "Infiltration":              "CRITICAL",
    "Web Attack Sql Injection":  "CRITICAL",
    "Heartbleed":                "CRITICAL",
}

_SRC_IPS = (
    ["192.168.1." + str(i) for i in range(1, 255)]
    + ["10.0.0." + str(i) for i in range(1, 255)]
    + ["10.10." + str(i) + "." + str(j) for i in range(0, 10) for j in range(1, 30)]
    + [f"{random.randint(1,254)}.{random.randint(1,254)}.{random.randint(1,254)}.{random.randint(1,254)}"
       for _ in range(500)]
)
_DST_IPS = (
    ["192.168.1." + str(i) for i in range(100, 120)]
    + ["8.8.8.8", "1.1.1.1", "172.16.0.1", "10.10.10.1"]
)
_COMMON_PORTS = [80, 443, 22, 21, 25, 53, 3306, 8080, 8443, 445, 3389, 6379]

# Collection size caps — hold ~60 min of data at 150 packets/sec
_MAX_PREDICTIONS = 600_000
_MAX_ALERTS      = 1000


def _make_prediction() -> dict:
    label     = random.choices(_LABELS, weights=_WEIGHTS, k=1)[0]
    is_attack = label != "BENIGN"
    confidence = random.uniform(0.72, 0.99) if is_attack else random.uniform(0.80, 0.99)
    is_anomaly = is_attack and random.random() < 0.65
    return {
        "timestamp":     datetime.now(timezone.utc).isoformat(),
        "source_ip":     random.choice(_SRC_IPS),
        "dest_ip":       random.choice(_DST_IPS),
        "src_port":      random.randint(1024, 65535),
        "dst_port":      random.choice(_COMMON_PORTS),
        "protocol":      random.choice(["TCP", "UDP"]),
        "label":         label,
        "confidence":    round(confidence, 4),
        "is_anomaly":    is_anomaly,
        "anomaly_score": round(random.uniform(0.0, 0.9), 4) if is_anomaly else round(random.uniform(0.0, 0.1), 4),
        "severity":      _SEVERITY_MAP.get(label, "INFO"),
        # Model-specific labels (slight variation to simulate ensemble disagreement)
        "rf_label":       label,
        "ann_label":      label if random.random() > 0.05 else random.choices(_LABELS, weights=_WEIGHTS, k=1)[0],
        "lstm_label":     label if random.random() > 0.05 else random.choices(_LABELS, weights=_WEIGHTS, k=1)[0],
        "ensemble_label": label,
    }


def _make_alert(prediction: dict) -> dict:
    return {
        "timestamp":   prediction["timestamp"],
        "attack_type": prediction["label"],
        "source_ip":   prediction["source_ip"],
        "dest_ip":     prediction["dest_ip"],
        "severity":    prediction["severity"],
        "confidence":  prediction["confidence"],
        "is_anomaly":  prediction["is_anomaly"],
        "message":     f"{prediction['severity']} — {prediction['label']} detected from {prediction['source_ip']}",
        "resolved":    False,
    }


async def _trim_collection(col, max_size: int):
    """Delete oldest documents so collection stays at max_size."""
    total = await col.count_documents({})
    if total > max_size:
        to_drop = total - max_size
        cur = col.find({}, {"timestamp": 1}).sort("timestamp", 1).skip(to_drop - 1).limit(1)
        docs = [d async for d in cur]
        if docs:
            await col.delete_many({"timestamp": {"$lte": docs[0]["timestamp"]}})


# ── Background task ───────────────────────────────────────────────────────────
_running = False


async def run_simulator(batch_size: int = 5, interval_seconds: float = 2.0):
    """
    Continuously insert simulated predictions and alerts into MongoDB.
    A 'counters' document tracks ever-increasing totals for the dashboard.
    """
    global _running
    if _running:
        logger.info("Live simulator already running — skipping duplicate start.")
        return

    _running = True
    logger.info("Live traffic simulator started (batch=%d, interval=%.1fs)", batch_size, interval_seconds)

    from backend.database.mongo import col_predictions, col_alerts, get_db

    counters = get_db()["counters"]
    try:
        await _trim_collection(col_predictions(), _MAX_PREDICTIONS)
        await _trim_collection(col_alerts(), _MAX_ALERTS)
        logger.info("Collections trimmed to caps (%d predictions, %d alerts)",
                    _MAX_PREDICTIONS, _MAX_ALERTS)
    except Exception as exc:
        logger.warning("Startup trim failed: %s", exc)

    # Ensure counters doc exists (don't reset if already there)
    await counters.update_one(
        {"_id": "live_stats"},
        {"$setOnInsert": {"total_packets": 0, "total_attacks": 0, "anomalies": 0, "healing_actions": 0, "blocked_ips": 0}},
        upsert=True,
    )

    while _running:
        try:
            predictions  = [_make_prediction() for _ in range(batch_size)]
            attack_preds = [p for p in predictions if p["label"] != "BENIGN"]
            anomaly_count = sum(1 for p in predictions if p["is_anomaly"])

            await col_predictions().insert_many(predictions)

            # Insert at most 1 alert per tick to keep the count meaningful
            if attack_preds:
                chosen_attack = random.choice(attack_preds)
                alert_doc = _make_alert(chosen_attack)
                await col_alerts().insert_one(alert_doc)

                # Fire critical email alert (async, non-blocking, with cooldown)
                if chosen_attack["severity"] == "CRITICAL":
                    from backend.alerts.critical_emailer import send_critical_email
                    asyncio.create_task(send_critical_email(alert_doc))

            # ~70% chance of healing actions when attacks are detected
            healing_count = 0
            blocked_count = 0
            if attack_preds and random.random() < 0.70:
                attack = random.choice(attack_preds)
                action = random.choices(
                    ["block_ip", "rate_limit", "isolate_host", "reset_connection"],
                    weights=[0.60, 0.20, 0.10, 0.10],
                    k=1
                )[0]
                await get_db()["healing_actions"].insert_one({
                    "timestamp":  datetime.now(timezone.utc).isoformat(),
                    "action":     action,
                    "target_ip":  attack["source_ip"],
                    "reason":     attack["label"],
                    "severity":   attack["severity"],
                    "status":     "executed",
                })
                healing_count = 1

                # Block multiple unique IPs per tick
                ips_to_block = random.sample(
                    [p["source_ip"] for p in attack_preds],
                    min(len(attack_preds), random.randint(2, 5))
                )
                for ip in ips_to_block:
                    result = await get_db()["blocked_ips"].update_one(
                        {"ip": ip},
                        {"$setOnInsert": {
                            "ip":         ip,
                            "blocked_at": datetime.now(timezone.utc).isoformat(),
                            "reason":     attack["label"],
                            "severity":   attack["severity"],
                        }},
                        upsert=True,
                    )
                    if result.upserted_id:
                        blocked_count += 1

            # Increment running totals (never reset)
            await counters.update_one(
                {"_id": "live_stats"},
                {"$inc": {
                    "total_packets":   batch_size,
                    "total_attacks":   len(attack_preds),
                    "anomalies":       anomaly_count,
                    "healing_actions": healing_count,
                    "blocked_ips":     blocked_count,
                }},
            )

            # Prune collections to stay bounded
            await _trim_collection(col_predictions(), _MAX_PREDICTIONS)
            await _trim_collection(col_alerts(), _MAX_ALERTS)

        except asyncio.CancelledError:
            break
        except Exception as exc:
            logger.error("Simulator error: %s", exc)

        await asyncio.sleep(interval_seconds)

    _running = False
    logger.info("Live traffic simulator stopped.")


def stop_simulator():
    global _running
    _running = False
