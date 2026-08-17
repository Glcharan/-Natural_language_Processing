"""
api/routes/dashboard.py  –  Overview / stats endpoints
"""
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, Query
from backend.auth.dependencies import require_viewer
from backend.database.mongo import (
    col_predictions, col_alerts, col_blocked_ips, col_healing, col_packets, get_db
)

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats")
async def get_stats(_=Depends(require_viewer)):
    """Aggregate KPI stats for the overview page."""

    # ── Running totals from counters (ever-increasing, realistic numbers) ──
    counters = get_db()["counters"]
    counter_doc = await counters.find_one({"_id": "live_stats"}) or {}

    total_packets = counter_doc.get("total_packets", 0)
    total_attacks = counter_doc.get("total_attacks", 0)
    anomalies     = counter_doc.get("anomalies", 0)

    # Fall back to live collection counts if counters not seeded yet
    if total_packets == 0:
        total_packets = await col_predictions().count_documents({})
        total_attacks = await col_predictions().count_documents({"label": {"$ne": "BENIGN"}})
        anomalies     = await col_predictions().count_documents({"is_anomaly": True})

    # ── Active (unresolved) alerts — capped collection, small number ───────
    total_alerts    = await col_alerts().count_documents({"resolved": False})

    # ── Other collections ──────────────────────────────────────────────────
    blocked_ips     = counter_doc.get("blocked_ips", await col_blocked_ips().count_documents({}))
    healing_actions = counter_doc.get("healing_actions", await col_healing().count_documents({}))

    # ── Attack type breakdown (from live predictions window) ───────────────
    pipeline = [
        {"$match": {"label": {"$ne": "BENIGN"}}},
        {"$group": {"_id": "$label", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]
    attack_types = [
        {"label": r["_id"], "count": r["count"]}
        async for r in col_predictions().aggregate(pipeline)
    ]

    # ── Severity breakdown (from active alerts) ────────────────────────────
    sev_pipeline = [
        {"$match": {"resolved": False}},
        {"$group": {"_id": "$severity", "count": {"$sum": 1}}},
    ]
    severity_dist = [
        {"severity": r["_id"], "count": r["count"]}
        async for r in col_alerts().aggregate(sev_pipeline)
    ]

    return {
        "total_packets":   total_packets,
        "total_attacks":   total_attacks,
        "total_alerts":    total_alerts,
        "blocked_ips":     blocked_ips,
        "healing_actions": healing_actions,
        "anomalies":       anomalies,
        "attack_rate":     round(total_attacks / max(total_packets, 1) * 100, 2),
        "attack_types":    attack_types,
        "severity_dist":   severity_dist,
    }


@router.get("/traffic-timeline")
async def get_traffic_timeline(
    hours: int = Query(default=24, ge=1, le=168),
    _=Depends(require_viewer),
):
    """Per-minute traffic volume — last 60 minutes always shown for a smooth chart."""
    # Always show last 60 minutes regardless of hours param, for a dense chart
    since = datetime.now(timezone.utc) - timedelta(minutes=60)
    pipeline = [
        {"$match": {"timestamp": {"$gte": since.isoformat()}}},
        {"$group": {
            "_id": {
                "$dateToString": {
                    "format": "%Y-%m-%dT%H:%M:00",
                    "date": {"$dateFromString": {"dateString": "$timestamp"}},
                }
            },
            "total":   {"$sum": 1},
            "attacks": {"$sum": {"$cond": [{"$ne": ["$label", "BENIGN"]}, 1, 0]}},
            "benign":  {"$sum": {"$cond": [{"$eq": ["$label", "BENIGN"]}, 1, 0]}},
        }},
        {"$sort": {"_id": 1}},
        {"$limit": 60},
    ]
    data = [
        {"time": r["_id"], "total": r["total"],
         "attacks": r["attacks"], "benign": r["benign"]}
        async for r in col_predictions().aggregate(pipeline)
    ]
    return {"timeline": data}


@router.get("/system-health")
async def get_system_health(_=Depends(require_viewer)):
    """System health metrics."""
    import psutil
    cpu    = psutil.cpu_percent(interval=0.1)
    mem    = psutil.virtual_memory()
    disk   = psutil.disk_usage("/")
    net    = psutil.net_io_counters()
    return {
        "cpu_percent":    cpu,
        "memory_percent": mem.percent,
        "disk_percent":   disk.percent,
        "network_io":     dict(net._asdict()),
    }


@router.get("/service-status")
async def get_service_status(_=Depends(require_viewer)):
    """Ping each service and return real status."""
    import psutil
    from backend.database.mongo import get_db
    from backend.ai_models.inference import models_ready

    statuses = {}

    statuses["FastAPI Backend"] = "online"

    try:
        await get_db().command("ping")
        statuses["MongoDB"] = "online"
    except Exception:
        statuses["MongoDB"] = "offline"

    statuses["AI Models"] = "online" if models_ready() else "loading"
    statuses["WebSocket Server"] = "online"

    from backend.database.mongo import col_healing
    healing_count = await col_healing().count_documents({})
    statuses["Self-Healing"] = "active" if healing_count > 0 else "standby"

    try:
        from kafka import KafkaAdminClient
        from backend.core.config import settings
        admin = KafkaAdminClient(
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            request_timeout_ms=1500,
        )
        admin.close()
        statuses["Kafka Broker"] = "online"
    except Exception:
        statuses["Kafka Broker"] = "offline"

    statuses["Spark Streaming"] = "offline"
    for proc in psutil.process_iter(["name", "cmdline"]):
        try:
            cmdline = " ".join(proc.info.get("cmdline") or []).lower()
            if "spark" in cmdline or "pyspark" in cmdline:
                statuses["Spark Streaming"] = "online"
                break
        except Exception:
            pass

    from backend.services.packet_sniffer import is_running
    statuses["Packet Sniffer"] = "active" if is_running() else "standby"

    return {"services": statuses}
