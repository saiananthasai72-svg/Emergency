"""Vehicle Agent: Tracks delivery vehicles and assigns available fleet units."""

from __future__ import annotations

import sqlite3
from typing import Any

from ..services.geo_service import haversine_km
from .base import BaseAgent


class VehicleAgent(BaseAgent):
    name = "Vehicle Agent"
    role_title = "Fleet & Simulated GPS Tracker"

    def select_vehicle(
        self,
        conn: sqlite3.Connection,
        supplier: dict[str, Any],
        required_units: int,
        emergency_id: int,
    ) -> dict[str, Any] | None:
        """Select the nearest unreserved Pending or Delivered vehicle with adequate capacity."""
        reserved_vehicle_ids = {
            int(r["vehicle_id"])
            for r in conn.execute(
                "SELECT vehicle_id FROM allocations WHERE vehicle_id IS NOT NULL AND status IN ('Pending Approval', 'Approved')"
            ).fetchall()
        }
        rows = conn.execute(
            "SELECT * FROM vehicles WHERE status IN ('Pending', 'Delivered')"
        ).fetchall()

        available = [dict(r) for r in rows if int(r["id"]) not in reserved_vehicle_ids]
        if not available:
            self.log(
                conn,
                f"No unreserved relief vehicles currently available for emergency #{emergency_id}.",
                level="WARN",
                emergency_id=emergency_id,
            )
            return None

        def _score(v: dict[str, Any]) -> float:
            dist = haversine_km(
                float(v["current_lat"]),
                float(v["current_lng"]),
                float(supplier["latitude"]),
                float(supplier["longitude"]),
            )
            cap_bonus = 20.0 if int(v["capacity_units"]) >= required_units else -40.0
            pending_bonus = 15.0 if v["status"] == "Pending" else 0.0
            return cap_bonus + pending_bonus - dist

        chosen = max(available, key=_score)
        self.log(
            conn,
            f"Assigned {chosen['vehicle_code']} ({chosen['vehicle_type']}, driver {chosen['driver_name']}) for emergency #{emergency_id}.",
            level="INFO",
            emergency_id=emergency_id,
        )
        return chosen
