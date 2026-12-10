"""RescueNet AI FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import FRONTEND_DIST_DIR
from .database import init_db
from .routers import (
    agents_router,
    allocations_router,
    analytics_router,
    auth_router,
    dashboard_router,
    emergencies_router,
    map_router,
    notifications_router,
    supplies_router,
    vehicles_router,
    weather_router,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="RescueNet AI",
    description="AI-Powered Emergency Response and Supply Chain Coordination Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    auth_router.router,
    dashboard_router.router,
    weather_router.router,
    map_router.router,
    supplies_router.router,
    vehicles_router.router,
    emergencies_router.router,
    allocations_router.router,
    agents_router.router,
    analytics_router.router,
    notifications_router.router,
):
    app.include_router(router)


@app.get("/api/health")
def health_check() -> dict:
    return {"status": "ok", "service": "RescueNet AI"}


if FRONTEND_DIST_DIR.exists():
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        candidate = FRONTEND_DIST_DIR / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))
