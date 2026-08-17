"""
api/routes/intel.py  –  Threat Intelligence endpoints
"""
from fastapi import APIRouter, Depends, Query
from backend.auth.dependencies import require_analyst
from backend.services.threat_intel import full_threat_check
from backend.database.mongo import col_threat_intel
from datetime import datetime, timezone

router = APIRouter(prefix="/api/intel", tags=["Threat Intelligence"])


@router.get("/check-ip/{ip}")
async def check_ip(ip: str, _=Depends(require_analyst)):
    """Run full threat intelligence check on an IP address."""
    result = await full_threat_check(ip)
    # Cache result in MongoDB
    result["checked_at"] = datetime.now(timezone.utc).isoformat()
    await col_threat_intel().update_one(
        {"ip": ip},
        {"$set": result},
        upsert=True,
    )
    return result


@router.get("/history")
async def get_intel_history(
    limit: int = Query(50, ge=1, le=200),
    _=Depends(require_analyst),
):
    cursor = col_threat_intel().find({}, {"_id": 0}).sort("checked_at", -1).limit(limit)
    return {"history": [doc async for doc in cursor]}
