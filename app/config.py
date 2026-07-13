# File: backend/app/config.py
import os


def _fix_db_url(url: str, async_driver: bool = False) -> str:
    """Render gives postgres://... — fix to postgresql:// and add asyncpg driver."""
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    if async_driver:
        if "postgresql://" in url and "+asyncpg" not in url:
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    else:
        # Strip any async driver for sync usage
        url = url.replace("postgresql+asyncpg://", "postgresql://")
    return url


_raw_db_url = os.getenv("DATABASE_URL", "")

if _raw_db_url:
    # Production or Docker: use PostgreSQL
    DATABASE_URL: str = _fix_db_url(_raw_db_url, async_driver=True)
    DATABASE_URL_SYNC: str = _fix_db_url(_raw_db_url, async_driver=False)
else:
    # Local dev: use SQLite (zero setup, no Docker needed)
    _db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "petsmatch.db")
    DATABASE_URL: str = f"sqlite+aiosqlite:///{_db_path}"
    DATABASE_URL_SYNC: str = f"sqlite:///{_db_path}"
JWT_SECRET: str = os.getenv("JWT_SECRET", "petsgram-mvp-secret-change-in-production")
JWT_ALGORITHM: str = "HS256"
JWT_EXPIRATION_HOURS: int = 72

# Matching defaults
DEFAULT_RADIUS_KM: float = 10.0
DEFAULT_TOP_K: int = 20
ALPHA: float = 0.6          # weight: similarity vs distance
LAMBDA_DECAY: float = 0.1   # distance penalty decay rate
MIN_MATCH_SCORE: float = 0.70  # only surface candidates scoring at or above this

# Temperament tag vocabulary (fixed for feature vector)
TEMPERAMENT_TAGS = [
    "friendly", "shy", "playful", "calm",
    "energetic", "protective", "curious", "independent",
]

SIZE_CLASSES = ["xs", "s", "m", "l", "xl"]
