"""
database/mongo.py  –  Async MongoDB client (Motor) with collection helpers
"""
import logging
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING, IndexModel
from backend.core.config import settings

logger = logging.getLogger(__name__)

_client: AsyncIOMotorClient = None
_db: AsyncIOMotorDatabase = None


async def connect_db():
    global _client, _db
    _client = AsyncIOMotorClient(settings.MONGO_URI)
    _db = _client[settings.MONGO_DB]
    await _ensure_indexes()
    logger.info("MongoDB connected → %s / %s", settings.MONGO_URI, settings.MONGO_DB)


async def close_db():
    global _client
    if _client:
        _client.close()
        logger.info("MongoDB connection closed.")


def get_db() -> AsyncIOMotorDatabase:
    if _db is None:
        raise RuntimeError("Database not initialised. Call connect_db() first.")
    return _db


# ── Collection shortcuts ──────────────────────────────────────────────────────
def col_logs():        return get_db()["logs"]
def col_alerts():      return get_db()["alerts"]
def col_predictions(): return get_db()["predictions"]
def col_blocked_ips(): return get_db()["blocked_ips"]
def col_threat_intel():return get_db()["threat_intel"]
def col_users():       return get_db()["users"]
def col_healing():     return get_db()["healing_actions"]
def col_packets():     return get_db()["packets"]


async def _ensure_indexes():
    db = get_db()
    await db["logs"].create_indexes([
        IndexModel([("timestamp", DESCENDING)]),
        IndexModel([("severity", ASCENDING)]),
    ])
    await db["alerts"].create_indexes([
        IndexModel([("timestamp", DESCENDING)]),
        IndexModel([("attack_type", ASCENDING)]),
        IndexModel([("source_ip", ASCENDING)]),
    ])
    await db["predictions"].create_indexes([
        IndexModel([("timestamp", DESCENDING)]),
        IndexModel([("label", ASCENDING)]),
    ])
    await db["blocked_ips"].create_indexes([
        IndexModel([("ip", ASCENDING)], unique=True),
        IndexModel([("blocked_at", DESCENDING)]),
    ])
    await db["users"].create_indexes([
        IndexModel([("username", ASCENDING)], unique=True),
    ])
    await db["packets"].create_indexes([
        IndexModel([("timestamp", DESCENDING)]),
    ])
    logger.info("MongoDB indexes ensured.")
