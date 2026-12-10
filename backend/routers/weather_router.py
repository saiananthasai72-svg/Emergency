"""Weather monitoring endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ..auth import get_current_user
from ..services.weather_service import get_weather_snapshot

router = APIRouter(prefix="/api/weather", tags=["Weather"])


@router.get("")
def get_weather(
    refresh: bool = Query(default=False),
    _: dict = Depends(get_current_user),
) -> dict:
    return get_weather_snapshot(force_refresh=refresh)
