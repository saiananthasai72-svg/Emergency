"""Emergency request submission, auto-classification, and management."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..ai_agents.emergency_agent import EmergencyAgent
from ..ai_agents.weather_agent import WeatherAgent
from ..auth import get_current_user, require_roles
from ..database import create_notification, get_db, utc_now_iso
from ..models import EmergencyCreate, EmergencyStatusUpdate

router = APIRouter(prefix="/api/emergencies", tags=["Emergencies"])

_emergency_agent = EmergencyAgent()
_weather_agent = WeatherAgent()


def _serialize_emergency(row) -> dict:
    d = dict(row)
    d["required_supplies"] = json.loads(d.pop("required_supplies_json") or "{}")
    return d


@router.get("")
def list_emergencies(
    priority: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    _: dict = Depends(get_current_user),
) -> dict:
    query = "SELECT * FROM emergencies WHERE 1 = 1"
    params: list = []
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    if status_filter:
        query += " AND status = ?"
        params.append(status_filter)
    if search:
        query += " AND (lower(requester_name) LIKE ? OR lower(location_name) LIKE ? OR lower(emergency_type) LIKE ?)"
        pat = f"%{search.strip().lower()}%"
        params.extend([pat, pat, pat])
    query += """
        ORDER BY
            CASE priority WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END,
            id DESC
    """
    with get_db() as conn:
        rows = [_serialize_emergency(r) for r in conn.execute(query, params).fetchall()]
    return {"emergencies": rows}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_emergency(
    payload: EmergencyCreate,
    user: dict = Depends(require_roles("Admin", "Relief Worker")),
) -> dict:
    clean_supplies = {k: int(v) for k, v in payload.required_supplies.items() if int(v) > 0}
    if not clean_supplies:
        raise HTTPException(
            status_code=400,
            detail="Please specify at least one required supply item with quantity > 0.",
        )

    now_iso = utc_now_iso()
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    with get_db() as conn:
        weather_snap = _weather_agent.analyze(conn)
        near_weather = _weather_agent.risk_near_coordinate(
            weather_snap, payload.latitude, payload.longitude
        )
        ai_priority, ai_reason = _emergency_agent.classify_request(
            conn,
            payload.emergency_type,
            payload.people_affected,
            clean_supplies,
            payload.description,
            weather_risk=near_weather["risk_level"],
        )
        final_priority = payload.priority_override or ai_priority
        if payload.priority_override and payload.priority_override != ai_priority:
            ai_reason = f"Manual override to {final_priority} (AI suggested {ai_priority}: {ai_reason})"

        cur = conn.execute(
            """
            INSERT INTO emergencies (
                requester_name, location_name, latitude, longitude, emergency_type,
                people_affected, required_supplies_json, description, priority,
                ai_priority_reason, status, created_by, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?, ?)
            """,
            (
                payload.requester_name.strip(),
                payload.location_name.strip(),
                payload.latitude,
                payload.longitude,
                payload.emergency_type.strip(),
                payload.people_affected,
                json.dumps(clean_supplies),
                payload.description.strip(),
                final_priority,
                ai_reason,
                user["id"],
                now_iso,
            ),
        )
        em_id = cur.lastrowid

        conn.execute(
            """
            INSERT INTO daily_operations (op_date, requests_received, deliveries_completed, supplies_distributed)
            VALUES (?, 1, 0, 0)
            ON CONFLICT(op_date) DO UPDATE SET requests_received = requests_received + 1
            """,
            (today_str,),
        )

        create_notification(
            conn,
            "New Request" if final_priority != "Critical" else "Emergency Alert",
            final_priority,
            f"New {final_priority} Request: {payload.requester_name}",
            f"{payload.emergency_type} at {payload.location_name} affecting {payload.people_affected} people.",
            em_id,
        )
        row = conn.execute("SELECT * FROM emergencies WHERE id = ?", (em_id,)).fetchone()
    return {"emergency": _serialize_emergency(row)}


@router.patch("/{emergency_id}/status")
def update_emergency_status(
    emergency_id: int,
    payload: EmergencyStatusUpdate,
    _: dict = Depends(require_roles("Admin")),
) -> dict:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM emergencies WHERE id = ?", (emergency_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Emergency not found")
        new_priority = payload.priority or row["priority"]
        conn.execute(
            "UPDATE emergencies SET status = ?, priority = ? WHERE id = ?",
            (payload.status, new_priority, emergency_id),
        )
        updated = conn.execute("SELECT * FROM emergencies WHERE id = ?", (emergency_id,)).fetchone()
    return {"emergency": _serialize_emergency(updated)}
