"""Route Agent: Identifies safe delivery routes avoiding blocked roads and hazards."""

from __future__ import annotations

import sqlite3
from typing import Any

from ..services.geo_service import compute_safe_route
from .base import BaseAgent


class RouteAgent(BaseAgent):
    name = "Route Agent"
    role_title = "Hazard-Aware Path Planner"

    def plan_safe_route(
        self,
        conn: sqlite3.Connection,
        supplier: dict[str, Any],
        emergency: dict[str, Any],
    ) -> dict[str, Any]:
        hazards = [
            dict(r)
            for r in conn.execute("SELECT * FROM hazards WHERE active = 1").fetchall()
        ]
        result = compute_safe_route(
            origin=(float(supplier["latitude"]), float(supplier["longitude"])),
            destination=(float(emergency["latitude"]), float(emergency["longitude"])),
            hazards=hazards,
        )
        avoided_note = (
            f" avoiding {', '.join(result['avoided_hazards'])}"
            if result["avoided_hazards"]
            else " along clear corridor"
        )
        self.update_state(
            conn,
            status="Active",
            current_task=f"Planned {result['distance_km']} km safe route{avoided_note}",
            metrics={
                "active_hazards": len(hazards),
                "last_distance_km": result["distance_km"],
                "last_eta_min": result["eta_minutes"],
            },
        )
        self.log(
            conn,
            f"Safe route for emergency #{emergency['id']}: {result['distance_km']} km, ETA {result['eta_minutes']} mins{avoided_note}.",
            level="INFO",
            emergency_id=int(emergency["id"]),
        )
        return result
