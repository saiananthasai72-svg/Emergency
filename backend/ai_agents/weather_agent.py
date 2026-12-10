"""Weather Agent: Monitors weather conditions and identifies disaster risks."""

from __future__ import annotations

import sqlite3
from typing import Any

from ..services.geo_service import haversine_km
from ..services.weather_service import get_weather_snapshot
from .base import BaseAgent


class WeatherAgent(BaseAgent):
    name = "Weather Agent"
    role_title = "Meteorological & Hazard Monitor"

    def analyze(self, conn: sqlite3.Connection, force_refresh: bool = False) -> dict[str, Any]:
        snapshot = get_weather_snapshot(force_refresh=force_refresh)
        high_risk_zones = [
            z for z in snapshot["zones"] if z["risk_level"] in ("High", "Severe")
        ]
        status = "Alert" if high_risk_zones else "Active"
        task = (
            f"Detected {len(high_risk_zones)} high-risk weather zones ({snapshot['source_summary']})"
            if high_risk_zones
            else f"All monitored zones nominal ({snapshot['source_summary']})"
        )
        self.update_state(
            conn,
            status=status,
            current_task=task,
            metrics={
                "high_risk_zones": len(high_risk_zones),
                "source": snapshot["source_summary"],
            },
        )
        if high_risk_zones:
            zone_names = ", ".join(z["name"] for z in high_risk_zones)
            self.log(
                conn,
                f"Elevated weather risk ({snapshot['source_summary']}): {zone_names}.",
                level="WARN",
            )
        else:
            self.log(conn, f"Weather scan completed ({snapshot['source_summary']}).", level="INFO")
        return snapshot

    def risk_near_coordinate(
        self, snapshot: dict[str, Any], lat: float, lng: float
    ) -> dict[str, Any]:
        nearest = min(
            snapshot["zones"],
            key=lambda z: haversine_km(lat, lng, z["latitude"], z["longitude"]),
        )
        return nearest
