"""Simulated GPS progression for relief vehicles along safe route waypoints."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from ..database import create_notification, get_db, utc_now_iso


def advance_vehicle_simulation() -> dict[str, Any]:
    """
    Advance all 'In Transit' vehicles one step along their assigned route waypoints.
    Clearly operates on simulated GPS positions and marks completed deliveries.
    """
    now_iso = utc_now_iso()
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    moved: list[str] = []
    completed: list[str] = []

    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM vehicles WHERE status = 'In Transit'"
        ).fetchall()

        for v in rows:
            route = json.loads(v["route_json"] or "[]")
            if not route:
                continue

            current_step = int(v["route_step"] or 0)
            next_step = current_step + 1

            if next_step < len(route):
                new_lat, new_lng = route[next_step]
                remaining_steps = max(1, len(route) - 1 - next_step)
                new_eta = (
                    0
                    if next_step == len(route) - 1
                    else max(6, int(round((v["eta_minutes"] or 24) * (remaining_steps / max(1, len(route) - 1)))))
                )

                if next_step >= len(route) - 1:
                    # Arrived at destination!
                    conn.execute(
                        """
                        UPDATE vehicles
                        SET current_lat = ?, current_lng = ?, route_step = ?,
                            eta_minutes = 0, status = 'Delivered',
                            location_label = 'Arrived at Relief Site (Simulated GPS)',
                            updated_at = ?
                        WHERE id = ?
                        """,
                        (new_lat, new_lng, next_step, now_iso, v["id"]),
                    )
                    completed.append(v["vehicle_code"])

                    em_id = v["assigned_emergency_id"]
                    if em_id:
                        conn.execute(
                            "UPDATE emergencies SET status = 'Resolved' WHERE id = ?",
                            (em_id,),
                        )
                        alloc = conn.execute(
                            """
                            SELECT id, allocated_items_json FROM allocations
                            WHERE emergency_id = ? AND vehicle_id = ? AND status = 'Approved'
                            """,
                            (em_id, v["id"]),
                        ).fetchone()
                        if alloc:
                            conn.execute(
                                "UPDATE allocations SET status = 'Completed', updated_at = ? WHERE id = ?",
                                (now_iso, alloc["id"]),
                            )
                            items = json.loads(alloc["allocated_items_json"] or "{}")
                            total_units = sum(int(qty) for qty in items.values())
                            conn.execute(
                                """
                                INSERT INTO daily_operations (op_date, requests_received, deliveries_completed, supplies_distributed)
                                VALUES (?, 0, 1, ?)
                                ON CONFLICT(op_date) DO UPDATE SET
                                    deliveries_completed = deliveries_completed + 1,
                                    supplies_distributed = supplies_distributed + excluded.supplies_distributed
                                """,
                                (today_str, total_units),
                            )

                    create_notification(
                        conn,
                        "Delivery Complete",
                        "Success",
                        f"Delivery Completed by {v['vehicle_code']}",
                        f"Simulated GPS confirms {v['vehicle_code']} ({v['driver_name']}) reached destination and delivered relief cargo.",
                        em_id,
                    )
                    conn.execute(
                        "INSERT INTO agent_logs (agent_name, level, message, emergency_id, created_at) VALUES (?, ?, ?, ?, ?)",
                        (
                            "Vehicle Agent",
                            "INFO",
                            f"Simulated GPS: {v['vehicle_code']} completed delivery to emergency #{em_id}.",
                            em_id,
                            now_iso,
                        ),
                    )
                else:
                    conn.execute(
                        """
                        UPDATE vehicles
                        SET current_lat = ?, current_lng = ?, route_step = ?,
                            eta_minutes = ?, location_label = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (
                            new_lat,
                            new_lng,
                            next_step,
                            new_eta,
                            f"Waypoint {next_step}/{len(route) - 1} (Simulated GPS)",
                            now_iso,
                            v["id"],
                        ),
                    )
                    moved.append(v["vehicle_code"])
                    conn.execute(
                        "INSERT INTO agent_logs (agent_name, level, message, emergency_id, created_at) VALUES (?, ?, ?, ?, ?)",
                        (
                            "Vehicle Agent",
                            "INFO",
                            f"Simulated GPS update: {v['vehicle_code']} progressed to waypoint {next_step}/{len(route) - 1} (ETA {new_eta} mins).",
                            v["assigned_emergency_id"],
                            now_iso,
                        ),
                    )

        # Refresh Vehicle Agent state summary
        in_transit = conn.execute("SELECT COUNT(*) FROM vehicles WHERE status = 'In Transit'").fetchone()[0]
        standby = conn.execute("SELECT COUNT(*) FROM vehicles WHERE status = 'Pending'").fetchone()[0]
        conn.execute(
            """
            UPDATE agent_states
            SET status = ?, current_task = ?, last_run_at = ?, metrics_json = ?
            WHERE agent_name = 'Vehicle Agent'
            """,
            (
                "Active" if in_transit > 0 else "Idle",
                f"Tracking {in_transit} In Transit (Simulated GPS), {standby} Standby",
                now_iso,
                json.dumps({"in_transit": in_transit, "standby": standby}),
            ),
        )

    return {
        "advanced": moved,
        "completed": completed,
        "is_simulated_gps": True,
        "timestamp": now_iso,
    }
