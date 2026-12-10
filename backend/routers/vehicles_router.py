"""Vehicle tracking and simulated GPS movement endpoints."""

from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..auth import get_current_user, require_roles
from ..database import get_db, utc_now_iso
from ..models import VehicleCreate, VehicleUpdate
from ..services.simulation import advance_vehicle_simulation

router = APIRouter(prefix="/api/vehicles", tags=["Vehicles"])


@router.get("")
def list_vehicles(
    status_filter: str | None = Query(default=None, alias="status"),
    _: dict = Depends(get_current_user),
) -> dict:
    query = """
        SELECT v.*, e.location_name AS emergency_location, e.requester_name AS emergency_name
        FROM vehicles v
        LEFT JOIN emergencies e ON e.id = v.assigned_emergency_id
        WHERE 1 = 1
    """
    params: list = []
    if status_filter:
        query += " AND v.status = ?"
        params.append(status_filter)
    query += " ORDER BY v.id"

    with get_db() as conn:
        rows = []
        for r in conn.execute(query, params).fetchall():
            d = dict(r)
            d["route"] = json.loads(d.pop("route_json") or "[]")
            d["is_simulated_gps"] = bool(d["is_simulated_gps"])
            rows.append(d)
    return {"vehicles": rows, "gps_mode": "Simulated GPS (Live GPS unavailable)"}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: VehicleCreate,
    _: dict = Depends(require_roles("Admin")),
) -> dict:
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM vehicles WHERE lower(vehicle_code) = lower(?)",
            (payload.vehicle_code.strip(),),
        ).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Vehicle ID already exists")
        cur = conn.execute(
            """
            INSERT INTO vehicles (
                vehicle_code, driver_name, vehicle_type, capacity_units,
                current_lat, current_lng, location_label, status,
                assigned_emergency_id, route_json, route_step, eta_minutes,
                is_simulated_gps, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending', NULL, '[]', 0, 0, 1, ?)
            """,
            (
                payload.vehicle_code.strip().upper(),
                payload.driver_name.strip(),
                payload.vehicle_type.strip(),
                payload.capacity_units,
                payload.current_lat,
                payload.current_lng,
                payload.location_label.strip(),
                utc_now_iso(),
            ),
        )
        row = dict(conn.execute("SELECT * FROM vehicles WHERE id = ?", (cur.lastrowid,)).fetchone())
        row["route"] = []
        row["is_simulated_gps"] = True
    return {"vehicle": row}


@router.patch("/{vehicle_id}")
def update_vehicle(
    vehicle_id: int,
    payload: VehicleUpdate,
    _: dict = Depends(require_roles("Admin")),
) -> dict:
    with get_db() as conn:
        existing = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Vehicle not found")
        new_driver = payload.driver_name.strip() if payload.driver_name else existing["driver_name"]
        new_status = payload.status or existing["status"]
        new_label = payload.location_label.strip() if payload.location_label else existing["location_label"]
        conn.execute(
            "UPDATE vehicles SET driver_name = ?, status = ?, location_label = ?, updated_at = ? WHERE id = ?",
            (new_driver, new_status, new_label, utc_now_iso(), vehicle_id),
        )
        row = dict(conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone())
        row["route"] = json.loads(row.pop("route_json") or "[]")
        row["is_simulated_gps"] = bool(row["is_simulated_gps"])
    return {"vehicle": row}


@router.post("/simulate/step")
def simulate_gps_step(_: dict = Depends(get_current_user)) -> dict:
    return advance_vehicle_simulation()
