"""
api/routes/threats.py  –  Threat monitoring, alerts, predictions
"""
from datetime import datetime, timezone, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel
from backend.auth.dependencies import require_viewer, require_analyst
from backend.database.mongo import col_predictions, col_alerts, col_packets
from backend.ai_models.inference import predict, get_shap_values

router = APIRouter(prefix="/api/threats", tags=["Threats"])


@router.get("/predictions")
async def get_predictions(
    limit: int = Query(50, ge=1, le=500),
    label: Optional[str] = None,
    _=Depends(require_viewer),
):
    query = {}
    if label and label.lower() != "all":
        # Use regex so "DoS" matches "DoS Hulk", "DoS GoldenEye", etc.
        import re
        query["label"] = {"$regex": re.escape(label), "$options": "i"}
    cursor = col_predictions().find(query, {"_id": 0}).sort("timestamp", -1).limit(limit)
    return {"predictions": [doc async for doc in cursor]}


@router.get("/alerts")
async def get_alerts(
    limit: int = Query(50, ge=1, le=500),
    severity: Optional[str] = None,
    attack_type: Optional[str] = None,
    _=Depends(require_viewer),
):
    query = {}
    if severity:
        query["severity"] = severity
    if attack_type:
        query["attack_type"] = attack_type
    cursor = col_alerts().find(query, {"_id": 0}).sort("timestamp", -1).limit(limit)
    return {"alerts": [doc async for doc in cursor]}


@router.get("/live-packets")
async def get_live_packets(
    limit: int = Query(100, ge=1, le=1000),
    _=Depends(require_viewer),
):
    cursor = col_packets().find({}, {"_id": 0}).sort("timestamp", -1).limit(limit)
    return {"packets": [doc async for doc in cursor]}


class PredictRequest(BaseModel):
    record: dict


@router.post("/predict")
async def predict_single(req: PredictRequest, _=Depends(require_analyst)):
    """Run AI inference on a single network flow record."""
    result = predict(req.record)
    return result


@router.post("/explain")
async def explain_prediction(req: PredictRequest, _=Depends(require_analyst)):
    """Get SHAP feature importance for a prediction."""
    shap_vals = get_shap_values(req.record)
    prediction = predict(req.record)
    return {
        "prediction":  prediction,
        "shap_values": shap_vals,
        "top_features": sorted(
            [{"feature": k, "importance": abs(v)} for k, v in shap_vals.items()],
            key=lambda x: x["importance"], reverse=True
        )[:15],
    }


@router.get("/attack-timeline")
async def get_attack_timeline(
    hours: int = Query(24, ge=1, le=168),
    _=Depends(require_viewer),
):
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    pipeline = [
        {"$match": {"timestamp": {"$gte": since}, "label": {"$ne": "BENIGN"}}},
        {"$group": {
            "_id": {
                "time":  {"$dateToString": {
                    "format": "%Y-%m-%dT%H:%M:00",
                    "date": {"$dateFromString": {"dateString": "$timestamp"}},
                }},
                "label": "$label",
            },
            "count": {"$sum": 1},
        }},
        {"$sort": {"_id.time": 1}},
        {"$limit": 500},
    ]
    data = [
        {"time": r["_id"]["time"], "label": r["_id"]["label"], "count": r["count"]}
        async for r in col_predictions().aggregate(pipeline)
    ]
    return {"timeline": data}
