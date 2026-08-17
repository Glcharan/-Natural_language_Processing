"""
backend/main.py
===============
FastAPI application entry point.
Registers all routers, WebSocket endpoints, CORS, and lifecycle hooks.

Run:
    uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
"""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from backend.core.config import settings
from backend.core.logging_config import logger
from backend.database.mongo import connect_db, close_db

# ── Route imports ─────────────────────────────────────────────────────────────
from backend.api.routes.auth       import router as auth_router
from backend.api.routes.dashboard  import router as dashboard_router
from backend.api.routes.threats    import router as threats_router
from backend.api.routes.firewall   import router as firewall_router
from backend.api.routes.logs       import router as logs_router
from backend.api.routes.websocket_routes import router as ws_router

# ── Seed default admin user ───────────────────────────────────────────────────
async def _seed_admin():
    from backend.database.mongo import col_users
    from backend.core.security import hash_password, verify_password
    existing = await col_users().find_one({"username": "admin"})
    correct_hash = hash_password("Admin@123")
    if not existing:
        await col_users().insert_one({
            "username":        "admin",
            "email":           "admin@cyberdefense.local",
            "hashed_password": correct_hash,
            "role":            "admin",
            "is_active":       True,
        })
        logger.info("Default admin user created (admin / Admin@123)")
    else:
        # Re-hash if the stored hash was created by old passlib (doesn't verify)
        if not verify_password("Admin@123", existing["hashed_password"]):
            await col_users().update_one(
                {"username": "admin"},
                {"$set": {"hashed_password": correct_hash}},
            )
            logger.info("Admin password hash refreshed (was created by old passlib)")


# ── Lifespan ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s v%s …", settings.APP_NAME, settings.APP_VERSION)
    await connect_db()
    await _seed_admin()

    # Pre-load AI models in background (non-blocking)
    from backend.ai_models.inference import _load_models
    loop = asyncio.get_event_loop()
    loop.run_in_executor(None, _load_models)

    # Start live traffic simulator so the WebSocket feed has real data
    from backend.services.live_simulator import run_simulator
    simulator_task = asyncio.create_task(run_simulator(batch_size=150, interval_seconds=1.0))

    yield

    # Graceful shutdown
    simulator_task.cancel()
    try:
        await simulator_task
    except asyncio.CancelledError:
        pass

    await close_db()
    logger.info("Application shutdown complete.")


# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Enterprise-grade autonomous AI cyber defense system with real-time threat detection.",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
)

# ── Middleware ────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(threats_router)
app.include_router(firewall_router)
app.include_router(logs_router)
app.include_router(ws_router)


@app.get("/api/health")
async def health():
    return {
        "status":  "healthy",
        "version": settings.APP_VERSION,
        "app":     settings.APP_NAME,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)
