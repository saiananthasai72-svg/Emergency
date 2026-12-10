"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = BASE_DIR / "backend"
FRONTEND_DIST_DIR = BASE_DIR / "frontend" / "dist"


def _load_dotenv() -> None:
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()

SECRET_KEY: str = os.getenv("RESCUENET_SECRET", "rescuenet-ai-dev-secret-2026")
_IS_READONLY_BACKEND: bool = bool(
    os.getenv("VERCEL")
    or os.getenv("VERCEL_ENV")
    or not os.access(BACKEND_DIR, os.W_OK)
)
_DEFAULT_DB_PATH = (
    "/tmp/rescuenet.db" if _IS_READONLY_BACKEND else str(BACKEND_DIR / "rescuenet.db")
)
DATABASE_PATH: Path = Path(os.getenv("DATABASE_PATH", _DEFAULT_DB_PATH))
if not DATABASE_PATH.is_absolute():
    DATABASE_PATH = BASE_DIR / DATABASE_PATH

# Optional PostgreSQL connection string for production scaling
DATABASE_URL: str = os.getenv("DATABASE_URL", "")

# Optional external APIs (deterministic fallback is always available)
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
OPENWEATHER_API_KEY: str = os.getenv("OPENWEATHER_API_KEY", "")

TOKEN_EXPIRY_HOURS: int = 24
SUPPLY_CATEGORIES: tuple[str, ...] = (
    "Food packets",
    "Drinking water",
    "Medicines",
    "First-aid kits",
    "Blankets",
    "Clothes",
    "Emergency equipment",
)
