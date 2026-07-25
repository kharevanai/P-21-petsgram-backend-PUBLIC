# File: backend/app/main.py
import os
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import time

from app.routes.auth_routes import router as auth_router
from app.routes.pet_routes import router as pet_router
from app.routes.discover_routes import router as discover_router
from app.routes.swipe_routes import router as swipe_router
from app.routes.match_routes import router as match_router
from app.routes.safety_routes import router as safety_router
from app.routes.demo_routes import router as demo_router

app = FastAPI(
    title="PetsMatch API",
    description="Pet-first social matching platform with safety-first pipeline",
    version="0.2.0",
)


@app.on_event("startup")
async def startup_create_tables():
    """Auto-create tables on startup (for SQLite local dev). Safe to call with PostgreSQL too."""
    from app.db import engine, is_sqlite, Base
    from app import models  # noqa: F401 — ensure models are imported so Base.metadata is populated
    if is_sqlite:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        # Auto-seed only if the DB is empty (first run).
        try:
            import subprocess, sys, os
            backend_dir = os.path.dirname(os.path.dirname(__file__))
            db_path = os.path.join(backend_dir, "petsmatch.db")
            if os.path.getsize(db_path) < 50000:  # small = probably empty
                subprocess.run([sys.executable, "seed.py"], cwd=backend_dir, check=False)
        except Exception:
            pass  # seed failure should not block startup

        # DEMO_RESET=1: clear all match state on startup so every demo begins with
        # zero matches. Keeps users and pets so login and discovery still work.
        if os.getenv("DEMO_RESET") == "1":
            from sqlalchemy import delete
            from app.models import Match, Message, Swipe
            async with engine.begin() as conn:
                await conn.execute(delete(Message))
                await conn.execute(delete(Match))
                await conn.execute(delete(Swipe))

# CORS — allow iOS simulator and local dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Simple rate limiting middleware (per-IP, 60 req/min)
_rate_store: dict[str, list[float]] = {}
RATE_LIMIT = 120  # requests
RATE_WINDOW = 60   # seconds


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()

    timestamps = _rate_store.get(client_ip, [])
    timestamps = [t for t in timestamps if now - t < RATE_WINDOW]

    if len(timestamps) >= RATE_LIMIT:
        return Response(content="Rate limit exceeded", status_code=429)

    timestamps.append(now)
    _rate_store[client_ip] = timestamps

    return await call_next(request)


# Serve locally stored pet images at /uploads (seed points some pets here).
_uploads_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
os.makedirs(_uploads_dir, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=_uploads_dir), name="uploads")

# Include routers
app.include_router(auth_router)
app.include_router(pet_router)
app.include_router(discover_router)
app.include_router(swipe_router)
app.include_router(match_router)
app.include_router(safety_router)
app.include_router(demo_router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "petsmatch"}
