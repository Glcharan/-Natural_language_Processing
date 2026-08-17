"""
api/routes/firewall.py  –  Firewall actions and blocked IPs management
"""
from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel, Field
from pydantic.networks import IPv4Address, IPv6Address
from typing import Union
from backend.auth.dependencies import require_analyst, require_admin
from backend.database.mongo import col_blocked_ips, col_healing
from backend.services.healing_engine import AsyncHealingEngine

router = APIRouter(prefix="/api/firewall", tags=["Firewall"])

# Accept both IPv4 and IPv6
AnyIP = Union[IPv4Address, IPv6Address]


class BlockIPRequest(BaseModel):
    ip:     str = Field(..., description="IPv4 or IPv6 address to block")
    reason: str = Field("Manual block", max_length=200)

    def validated_ip(self) -> str:
        """Validate and return the IP as a string."""
        try:
            # Try IPv4 first, then IPv6
            try:
                return str(IPv4Address(self.ip))
            except Exception:
                return str(IPv6Address(self.ip))
        except Exception:
            raise ValueError(f"Invalid IP address: {self.ip}")


class BulkUnblockRequest(BaseModel):
    ips: List[str] = Field(..., min_length=1, max_length=100)


@router.get("/blocked-ips")
async def get_blocked_ips(
    limit: int = Query(5000, ge=1, le=5000),
    _=Depends(require_analyst),
):
    cursor = col_blocked_ips().find({}, {"_id": 0}).sort("blocked_at", -1).limit(limit)
    return {"blocked_ips": [doc async for doc in cursor]}


@router.post("/block-ip")
async def block_ip(req: BlockIPRequest, _=Depends(require_analyst)):
    """Manually block an IP address."""
    try:
        validated = req.validated_ip()
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    # Check if already blocked
    existing = await col_blocked_ips().find_one({"ip": validated})
    if existing:
        raise HTTPException(status_code=409, detail=f"IP {validated} is already blocked")

    engine = AsyncHealingEngine()
    await engine.execute(validated, "Manual", "HIGH")
    return {"message": f"IP {validated} blocked successfully", "ip": validated}


@router.delete("/unblock-ip/{ip}")
async def unblock_ip(ip: str, _=Depends(require_admin)):
    """Unblock a previously blocked IP."""
    # Validate IP
    try:
        try:
            validated = str(IPv4Address(ip))
        except Exception:
            validated = str(IPv6Address(ip))
    except Exception:
        raise HTTPException(status_code=422, detail=f"Invalid IP address: {ip}")

    existing = await col_blocked_ips().find_one({"ip": validated})
    if not existing:
        raise HTTPException(status_code=404, detail=f"IP {validated} is not in the blocked list")

    engine = AsyncHealingEngine()
    await engine.unblock_ip(validated)
    return {"message": f"IP {validated} unblocked successfully"}


@router.delete("/unblock-ips")
async def bulk_unblock_ips(req: BulkUnblockRequest, _=Depends(require_admin)):
    """Bulk unblock multiple IPs in a single request."""
    results = {"unblocked": [], "failed": [], "not_found": []}
    engine = AsyncHealingEngine()

    for ip_str in req.ips:
        try:
            try:
                validated = str(IPv4Address(ip_str))
            except Exception:
                validated = str(IPv6Address(ip_str))
        except Exception:
            results["failed"].append({"ip": ip_str, "reason": "Invalid IP address"})
            continue

        existing = await col_blocked_ips().find_one({"ip": validated})
        if not existing:
            results["not_found"].append(validated)
            continue

        try:
            await engine.unblock_ip(validated)
            results["unblocked"].append(validated)
        except Exception as e:
            results["failed"].append({"ip": validated, "reason": str(e)})

    return results


@router.get("/healing-actions")
async def get_healing_actions(
    limit: int = Query(500, ge=1, le=2000),
    _=Depends(require_analyst),
):
    cursor = col_healing().find({}, {"_id": 0}).sort("timestamp", -1).limit(limit)
    return {"actions": [doc async for doc in cursor]}
