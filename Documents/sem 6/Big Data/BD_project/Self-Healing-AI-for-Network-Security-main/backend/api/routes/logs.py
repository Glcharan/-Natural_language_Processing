"""
api/routes/logs.py  –  System logs endpoint
"""
from fastapi import APIRouter, Depends, Query
from typing import Optional
from backend.auth.dependencies import require_viewer
from backend.database.mongo import col_predictions, col_alerts, col_healing

router = APIRouter(prefix="/api/logs", tags=["Logs"])


@router.get("/")
async def get_logs(
    limit: int = Query(200, ge=1, le=1000),
    severity: Optional[str] = None,
    _=Depends(require_viewer),
):
    """Combined log stream from predictions + alerts + healing actions."""
    query = {}
    if severity:
        query["severity"] = severity

    pred_cursor    = col_predictions().find(query, {"_id": 0}).sort("timestamp", -1).limit(limit // 3)
    alert_cursor   = col_alerts().find(query, {"_id": 0}).sort("timestamp", -1).limit(limit // 3)
    healing_cursor = col_healing().find({}, {"_id": 0}).sort("timestamp", -1).limit(limit // 3)

    predictions = [{"type": "prediction", **doc} async for doc in pred_cursor]
    alerts      = [{"type": "alert",      **doc} async for doc in alert_cursor]
    healings    = [{"type": "healing",    **doc} async for doc in healing_cursor]

    combined = sorted(
        predictions + alerts + healings,
        key=lambda x: x.get("timestamp", ""),
        reverse=True,
    )[:limit]

    return {"logs": combined, "total": len(combined)}
