"""Vercel serverless entrypoint for the RescueNet AI FastAPI backend."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = str(Path(__file__).resolve().parent.parent)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.database import init_db
from backend.main import app

init_db()

__all__ = ["app"]
