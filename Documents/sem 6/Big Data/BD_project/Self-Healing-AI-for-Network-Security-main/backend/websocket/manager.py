"""
websocket/manager.py
====================
WebSocket connection manager for real-time dashboard updates.
Broadcasts events to all connected clients.
"""
import asyncio
import json
import logging
from typing import Dict, List, Set
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages all active WebSocket connections with room/channel support."""

    def __init__(self):
        # channel → set of WebSocket connections
        self._channels: Dict[str, Set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, channel: str = "global"):
        await websocket.accept()
        async with self._lock:
            if channel not in self._channels:
                self._channels[channel] = set()
            self._channels[channel].add(websocket)
        logger.info("WS connected: channel=%s  total=%d", channel, self.total_connections)

    async def disconnect(self, websocket: WebSocket, channel: str = "global"):
        async with self._lock:
            self._channels.get(channel, set()).discard(websocket)
        logger.info("WS disconnected: channel=%s", channel)

    async def broadcast(self, message: dict, channel: str = "global"):
        """Broadcast a JSON message to all clients in a channel."""
        payload = json.dumps(message, default=str)
        dead: List[WebSocket] = []

        for ws in list(self._channels.get(channel, set())):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)

        # Clean up dead connections
        async with self._lock:
            for ws in dead:
                self._channels.get(channel, set()).discard(ws)

    async def broadcast_all(self, message: dict):
        """Broadcast to ALL channels."""
        for channel in list(self._channels.keys()):
            await self.broadcast(message, channel)

    @property
    def total_connections(self) -> int:
        return sum(len(v) for v in self._channels.values())


# Global singleton
ws_manager = ConnectionManager()
