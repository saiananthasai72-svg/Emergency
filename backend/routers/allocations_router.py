"""Smart AI relief allocation proposals and Administrator dispatch approval."""

from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException, Query

from ..ai_agents.coordinator_agent import CoordinatorAgent
from ..auth import get_current_user, require_roles
from ..database import create_notification, get_db, utc_now_iso
from ..models import AllocationDecision

router = APIRouter(prefix="/api/allocations", tags=["Allocations"])

_coordinator = CoordinatorAgent()


def _fetch_allocation_rows(conn, status_filter: str | None = None) -> list[dict]:
    query = """
        SELECT a.*,
               e.requester_name, e.location_name, e.emergency_type, e.priority, e.people_affected,
               s.name AS supplier_name, s.region AS supplier_region,
               v.vehicle_code, v.driver_name, v.status AS vehicle_status
        FROM allocations a
        JOIN emergencies e ON e.id = a.emergency_id
        JOIN suppliers s ON s.id = a.supplier_id
        LEFT JOIN vehicles v ON v.id = a.vehicle_id
        WHERE 1 = 1
    """
    params: list = []
    if status_filter:
        query += " AND a.status = ?"
        params.append(status_filter)
    query += " ORDER BY CASE a.status WHEN 'Pending Approval' THEN 1 WHEN 'Approved' THEN 2 WHEN 'Completed' THEN 3 ELSE 4 END, a.id DESC"
    result = []
    for r in conn.execute(query, params).fetchall():
        d = dict(r)
        d["allocated_items"] = json.loads(d.pop("allocated_items_json") or "{}")
        d["route"] = json.loads(d.pop("route_json") or "[]")
        result.append(d)
    return result


@router.get("")
def list_allocations(
    status_filter: str | None = Query(default=None, alias="status"),
    _: dict = Depends(get_current_user),
) -> dict:
    with get_db() as conn:
        allocations = _fetch_allocation_rows(conn, status_filter)
    return {"allocations": allocations}


@router.post("/propose/{emergency_id}")
def propose_for_emergency(
    emergency_id: int,
    _: dict = Depends(require_roles("Admin", "Relief Worker")),
) -> dict:
    with get_db() as conn:
        em = conn.execute("SELECT id FROM emergencies WHERE id = ?", (emergency_id,)).fetchone()
        if not em:
            raise HTTPException(status_code=404, detail="Emergency not found")
        result = _coordinator.run_coordination_cycle(conn, target_emergency_id=emergency_id)
        allocations = _fetch_allocation_rows(conn)
    return {"result": result, "allocations": allocations}


@router.post("/{allocation_id}/approve")
def approve_allocation(
    allocation_id: int,
    payload: AllocationDecision,
    admin_user: dict = Depends(require_roles("Admin")),
) -> dict:
    """
    Administrator confirms an AI allocation proposal:
    - Verifies no shortage before deducting supplier inventory atomically
    - Updates vehicle status to 'In Transit' with assigned safe route
    - Marks emergency 'Allocated' and notifies the system
    """
    now_iso = utc_now_iso()
    with get_db() as conn:
        alloc = conn.execute("SELECT * FROM allocations WHERE id = ?", (allocation_id,)).fetchone()
        if not alloc:
            raise HTTPException(status_code=404, detail="Allocation proposal not found")
        if alloc["status"] != "Pending Approval":
            raise HTTPException(status_code=400, detail=f"Allocation is already {alloc['status']}.")

        items: dict[str, int] = json.loads(alloc["allocated_items_json"] or "{}")
        supplier_id = int(alloc["supplier_id"])

        # Deduct supplies cleanly across matching category SKUs at this supplier
        for category, needed_qty in items.items():
            remaining = int(needed_qty)
            sku_rows = conn.execute(
                "SELECT id, item_name, quantity, min_threshold FROM supplies WHERE supplier_id = ? AND category = ? ORDER BY quantity DESC",
                (supplier_id, category),
            ).fetchall()
            total_avail = sum(int(r["quantity"]) for r in sku_rows)
            if total_avail < remaining:
                raise HTTPException(
                    status_code=409,
                    detail=f"Insufficient stock for {category} at supplier depot (need {remaining}, available {total_avail}).",
                )
            for sku in sku_rows:
                if remaining <= 0:
                    break
                take = min(int(sku["quantity"]), remaining)
                new_qty = int(sku["quantity"]) - take
                conn.execute(
                    "UPDATE supplies SET quantity = ?, updated_at = ? WHERE id = ?",
                    (new_qty, now_iso, sku["id"]),
                )
                remaining -= take
                if new_qty <= int(sku["min_threshold"]):
                    create_notification(
                        conn,
                        "Low Stock",
                        "Warning",
                        f"Low Stock After Dispatch: {sku['item_name']}",
                        f"Remaining quantity is {new_qty} (threshold {sku['min_threshold']}).",
                        sku["id"],
                    )

        # Assign and dispatch vehicle
        route = json.loads(alloc["route_json"] or "[]")
        if alloc["vehicle_id"]:
            start_lat, start_lng = (route[0][0], route[0][1]) if route else (9.9674, 76.2673)
            conn.execute(
                """
                UPDATE vehicles
                SET status = 'In Transit',
                    assigned_emergency_id = ?,
                    route_json = ?,
                    route_step = 0,
                    eta_minutes = ?,
                    current_lat = ?,
                    current_lng = ?,
                    location_label = 'Dispatched from Depot (Simulated GPS)',
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    alloc["emergency_id"],
                    alloc["route_json"],
                    alloc["eta_minutes"],
                    start_lat,
                    start_lng,
                    now_iso,
                    alloc["vehicle_id"],
                ),
            )

        conn.execute(
            "UPDATE emergencies SET status = 'Allocated' WHERE id = ?",
            (alloc["emergency_id"],),
        )
        conn.execute(
            """
            UPDATE allocations
            SET status = 'Approved', approved_by = ?, decision_notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (admin_user["id"], payload.notes.strip() or "Approved by Administrator", now_iso, allocation_id),
        )
        conn.execute(
            "INSERT INTO agent_logs (agent_name, level, message, emergency_id, created_at) VALUES (?, ?, ?, ?, ?)",
            (
                "Coordinator Agent",
                "INFO",
                f"Admin {admin_user['name']} approved Allocation #{allocation_id}. Relief convoy dispatched!",
                alloc["emergency_id"],
                now_iso,
            ),
        )
        create_notification(
            conn,
            "Vehicle Update",
            "Info",
            f"Relief Convoy Dispatched (Allocation #{allocation_id})",
            f"Admin approved dispatch for Emergency #{alloc['emergency_id']}. Vehicle is now In Transit.",
            alloc["emergency_id"],
        )
        updated = _fetch_allocation_rows(conn)
    return {"approved": True, "allocations": updated}


@router.post("/{allocation_id}/reject")
def reject_allocation(
    allocation_id: int,
    payload: AllocationDecision,
    admin_user: dict = Depends(require_roles("Admin")),
) -> dict:
    now_iso = utc_now_iso()
    with get_db() as conn:
        alloc = conn.execute("SELECT * FROM allocations WHERE id = ?", (allocation_id,)).fetchone()
        if not alloc:
            raise HTTPException(status_code=404, detail="Allocation proposal not found")
        if alloc["status"] != "Pending Approval":
            raise HTTPException(status_code=400, detail=f"Allocation is already {alloc['status']}.")

        conn.execute(
            """
            UPDATE allocations
            SET status = 'Rejected', approved_by = ?, decision_notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (admin_user["id"], payload.notes.strip() or "Rejected by Administrator", now_iso, allocation_id),
        )
        conn.execute(
            "INSERT INTO agent_logs (agent_name, level, message, emergency_id, created_at) VALUES (?, ?, ?, ?, ?)",
            (
                "Coordinator Agent",
                "WARN",
                f"Admin {admin_user['name']} rejected Allocation #{allocation_id}: {payload.notes or 'No reason specified'}",
                alloc["emergency_id"],
                now_iso,
            ),
        )
        updated = _fetch_allocation_rows(conn)
    return {"rejected": True, "allocations": updated}
