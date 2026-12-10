"""Interactive map data and hazard/blocked road management."""

from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import get_current_user, require_roles
from ..database import create_notification, get_db, utc_now_iso
from ..models import HazardCreate

router = APIRouter(prefix="/api/map", tags=["Map"])


@router.get("/data")
def get_map_data(_: dict = Depends(get_current_user)) -> dict:
    with get_db() as conn:
        emergencies = []
        for r in conn.execute("SELECT * FROM emergencies ORDER BY id DESC").fetchall():
            d = dict(r)
            d["required_supplies"] = json.loads(d.pop("required_supplies_json") or "{}")
            emergencies.append(d)

        suppliers = [dict(r) for r in conn.execute("SELECT * FROM suppliers").fetchall()]
        hazards = [dict(r) for r in conn.execute("SELECT * FROM hazards ORDER BY id DESC").fetchall()]

        vehicles = []
        for r in conn.execute("SELECT * FROM vehicles ORDER BY id").fetchall():
            d = dict(r)
            d["route"] = json.loads(d.pop("route_json") or "[]")
            d["is_simulated_gps"] = bool(d["is_simulated_gps"])
            vehicles.append(d)

        routes = []
        for r in conn.execute(
            """
            SELECT a.id, a.emergency_id, a.supplier_id, a.vehicle_id, a.route_json,
                   a.distance_km, a.eta_minutes, a.status,
                   e.location_name AS emergency_location, s.name AS supplier_name
            FROM allocations a
            JOIN emergencies e ON e.id = a.emergency_id
            JOIN suppliers s ON s.id = a.supplier_id
            WHERE a.status IN ('Pending Approval', 'Approved')
            ORDER BY a.id DESC
            """
        ).fetchall():
            d = dict(r)
            d["waypoints"] = json.loads(d.pop("route_json") or "[]")
            routes.append(d)

    return {
        "emergencies": emergencies,
        "suppliers": suppliers,
        "hazards": hazards,
        "vehicles": vehicles,
        "routes": routes,
    }


@router.post("/hazards", status_code=status.HTTP_201_CREATED)
def add_hazard(
    payload: HazardCreate,
    _: dict = Depends(require_roles("Admin", "Relief Worker")),
) -> dict:
    now_iso = utc_now_iso()
    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO hazards (name, hazard_type, severity, latitude, longitude, radius_km, description, active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (
                payload.name,
                payload.hazard_type,
                payload.severity,
                payload.latitude,
                payload.longitude,
                payload.radius_km,
                payload.description,
                now_iso,
            ),
        )
        create_notification(
            conn,
            "Emergency Alert",
            "High" if payload.severity in ("High", "Critical") else "Warning",
            f"Road Hazard Marked: {payload.name}",
            f"{payload.hazard_type} ({payload.severity}) logged. Route Agent will detour around this zone.",
            cur.lastrowid,
        )
        row = conn.execute("SELECT * FROM hazards WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"hazard": dict(row)}


@router.patch("/hazards/{hazard_id}/toggle")
def toggle_hazard(
    hazard_id: int,
    _: dict = Depends(require_roles("Admin")),
) -> dict:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM hazards WHERE id = ?", (hazard_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Hazard not found")
        new_active = 0 if row["active"] else 1
        conn.execute("UPDATE hazards SET active = ? WHERE id = ?", (new_active, hazard_id))
        updated = conn.execute("SELECT * FROM hazards WHERE id = ?", (hazard_id,)).fetchone()
    return {"hazard": dict(updated)}


@router.delete("/hazards/{hazard_id}")
def delete_hazard(
    hazard_id: int,
    _: dict = Depends(require_roles("Admin")),
) -> dict:
    with get_db() as conn:
        cur = conn.execute("DELETE FROM hazards WHERE id = ?", (hazard_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Hazard not found")
    return {"deleted": True}
