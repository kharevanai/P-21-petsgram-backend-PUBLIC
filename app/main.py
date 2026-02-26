# File: backend/app/main.py
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import time

from app.routes.auth_routes import router as auth_router
from app.routes.pet_routes import router as pet_router
from app.routes.discover_routes import router as discover_router
from app.routes.swipe_routes import router as swipe_router
from app.routes.match_routes import router as match_router
from app.routes.safety_routes import router as safety_router

app = FastAPI(
    title="Petsgram API",
    description="Pet-first social matching platform with safety-first pipeline",
    version="0.1.0",
)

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


# Include routers
app.include_router(auth_router)
app.include_router(pet_router)
app.include_router(discover_router)
app.include_router(swipe_router)
app.include_router(match_router)
app.include_router(safety_router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "petsgram"}
