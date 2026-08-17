"""
api/routes/websocket_routes.py  –  WebSocket endpoints for real-time updates
"""
import asyncio
import json
import logging
from datetime import datetime, timezone
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status
from backend.websocket.manager import ws_manager
from backend.database.mongo import col_predictions, col_alerts, get_db
from backend.core.security import decode_token

logger = logging.getLogger(__name__)
router = APIRouter(tags=["WebSocket"])


def _validate_ws_token(token: str) -> bool:
    """Return True if the token is valid, False otherwise."""
    if not token:
        return False
    payload = decode_token(token)
    return payload is not None


@router.websocket("/ws/live")
async def websocket_live(websocket: WebSocket, token: str = Query(default="")):
    """
    Main real-time WebSocket feed.
    Streams live predictions, alerts, and system stats every 2 seconds.
    Requires a valid JWT token as a query parameter.
    """
    if not _validate_ws_token(token):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        logger.warning("WS /ws/live rejected: invalid or missing token")
        return

    await ws_manager.connect(websocket, channel="live")
    last_ts = datetime.now(timezone.utc).isoformat()

    try:
        while True:
            # Only fetch predictions newer than last tick — avoids sending same rows repeatedly
            new_pred_cursor = (
                col_predictions()
                .find({"timestamp": {"$gt": last_ts}}, {"_id": 0})
                .sort("timestamp", -1)
                .limit(20)
            )
            predictions = [doc async for doc in new_pred_cursor]

            # Update cursor timestamp so next tick only gets newer docs
            if predictions:
                last_ts = predictions[0]["timestamp"]

            alert_cursor = col_alerts().find({}, {"_id": 0}).sort("timestamp", -1).limit(5)
            alerts = [doc async for doc in alert_cursor]

            # Read running totals from counters (never pruned)
            counters = get_db()["counters"]
            stats_doc = await counters.find_one({"_id": "live_stats"})
            total   = stats_doc["total_packets"] if stats_doc else 0
            attacks = stats_doc["total_attacks"]  if stats_doc else 0

            payload = {
                "type":        "live_update",
                "timestamp":   datetime.now(timezone.utc).isoformat(),
                "predictions": predictions,
                "alerts":      alerts,
                "stats": {
                    "total_packets": total,
                    "total_attacks": attacks,
                    "attack_rate":   round(attacks / max(total, 1) * 100, 2),
                },
            }
            await websocket.send_text(json.dumps(payload, default=str))
            await asyncio.sleep(2)

    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, channel="live")
    except Exception as exc:
        logger.error("WebSocket /ws/live error: %s", exc)
        await ws_manager.disconnect(websocket, channel="live")


@router.websocket("/ws/alerts")
async def websocket_alerts(websocket: WebSocket, token: str = Query(default="")):
    """
    Dedicated WebSocket for real-time alert stream.
    Pushes a 'new_alert' event whenever a new alert appears since last check.
    Requires a valid JWT token as a query parameter.
    """
    if not _validate_ws_token(token):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        logger.warning("WS /ws/alerts rejected: invalid or missing token")
        return

    await ws_manager.connect(websocket, channel="alerts")
    # Use ISO string for comparison — store as string to match DB format
    last_seen_ts = datetime.now(timezone.utc).isoformat()

    try:
        while True:
            # Full snapshot on every tick (for initial load and catch-up)
            try:
                cursor = col_alerts().find({}, {"_id": 0}).sort("timestamp", -1).limit(20)
                alerts = [doc async for doc in cursor]
                await websocket.send_text(json.dumps({
                    "type":   "alerts_snapshot",
                    "alerts": alerts,
                }, default=str))

                # Push individual new-alert events
                new_cursor = col_alerts().find(
                    {"timestamp": {"$gt": last_seen_ts}},
                    {"_id": 0}
                ).sort("timestamp", -1)
                new_alerts = [doc async for doc in new_cursor]

                for alert in new_alerts:
                    await websocket.send_text(json.dumps({
                        "type":  "new_alert",
                        "alert": alert,
                    }, default=str))

                if new_alerts:
                    ts = new_alerts[0].get("timestamp", last_seen_ts)
                    last_seen_ts = ts if isinstance(ts, str) else ts.isoformat()

            except WebSocketDisconnect:
                raise  # propagate to outer handler
            except RuntimeError as re:
                # Socket already closed — exit loop cleanly
                if "close message" in str(re).lower():
                    break
                logger.error("WS /ws/alerts runtime error: %s", re)
                break
            except Exception as db_exc:
                logger.error("WS /ws/alerts error: %s", db_exc)

            await asyncio.sleep(3)

    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, channel="alerts")
    except Exception as exc:
        logger.error("WebSocket /ws/alerts error: %s", exc)
        await ws_manager.disconnect(websocket, channel="alerts")
