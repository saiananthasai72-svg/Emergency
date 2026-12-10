"""Coordinator Agent: Orchestrates all specialist agents and prepares safe dispatches."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from ..database import create_notification, utc_now_iso
from .base import BaseAgent
from .emergency_agent import EmergencyAgent
from .route_agent import RouteAgent
from .supply_agent import SupplyAgent
from .vehicle_agent import VehicleAgent
from .weather_agent import WeatherAgent

PRIORITY_RANK = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}


class CoordinatorAgent(BaseAgent):
    name = "Coordinator Agent"
    role_title = "Multi-Agent Orchestrator"

    def __init__(self) -> None:
        self.weather_agent = WeatherAgent()
        self.supply_agent = SupplyAgent()
        self.route_agent = RouteAgent()
        self.vehicle_agent = VehicleAgent()
        self.emergency_agent = EmergencyAgent()

    def run_coordination_cycle(
        self, conn: sqlite3.Connection, target_emergency_id: int | None = None
    ) -> dict[str, Any]:
        """
        Execute a full multi-agent coordination pass:
        1. Weather Agent scans current weather & flood/storm hazards.
        2. Supply Agent audits regional inventory & low-stock alerts.
        3. Emergency Agent ranks Pending requests without active allocations.
        4. Supply + Route + Vehicle Agents build safe non-duplicate dispatch proposals
           queued for Administrator Approval.
        """
        now_iso = utc_now_iso()
        weather_snapshot = self.weather_agent.analyze(conn)
        supply_audit = self.supply_agent.scan_inventory(conn)

        if target_emergency_id is not None:
            em_rows = conn.execute(
                "SELECT * FROM emergencies WHERE id = ? AND status != 'Resolved'",
                (target_emergency_id,),
            ).fetchall()
        else:
            em_rows = conn.execute(
                "SELECT * FROM emergencies WHERE status IN ('Pending', 'Allocated')"
            ).fetchall()

        emergencies = sorted(
            [dict(r) for r in em_rows],
            key=lambda e: (-PRIORITY_RANK.get(e["priority"], 1), e["created_at"]),
        )

        created_proposals: list[dict[str, Any]] = []
        skipped: list[dict[str, Any]] = []

        for em in emergencies:
            em_id = int(em["id"])
            # Prevent duplicate allocations
            existing = conn.execute(
                """
                SELECT id, status FROM allocations
                WHERE emergency_id = ? AND status IN ('Pending Approval', 'Approved')
                """,
                (em_id,),
            ).fetchone()
            if existing:
                skipped.append(
                    {
                        "emergency_id": em_id,
                        "reason": f"Duplicate prevented: allocation #{existing['id']} already {existing['status']}.",
                    }
                )
                continue

            required = json.loads(em["required_supplies_json"] or "{}")
            near_weather = self.weather_agent.risk_near_coordinate(
                weather_snapshot, float(em["latitude"]), float(em["longitude"])
            )
            # Re-verify priority with Emergency Agent
            priority, priority_reason = self.emergency_agent.classify_request(
                conn,
                em["emergency_type"],
                int(em["people_affected"]),
                required,
                em["description"],
                weather_risk=near_weather["risk_level"],
            )
            if PRIORITY_RANK.get(priority, 1) > PRIORITY_RANK.get(em["priority"], 1):
                conn.execute(
                    "UPDATE emergencies SET priority = ?, ai_priority_reason = ? WHERE id = ?",
                    (priority, priority_reason, em_id),
                )

            match = self.supply_agent.match_supplier(conn, em, required)
            if not match:
                skipped.append(
                    {
                        "emergency_id": em_id,
                        "reason": "Insufficient regional inventory for required supplies.",
                    }
                )
                continue

            supplier = match["supplier"]
            route = self.route_agent.plan_safe_route(conn, supplier, em)
            total_units = sum(match["fulfilled"].values())
            vehicle = self.vehicle_agent.select_vehicle(conn, supplier, total_units, em_id)
            if not vehicle:
                skipped.append(
                    {
                        "emergency_id": em_id,
                        "reason": "No unreserved delivery vehicle currently available.",
                    }
                )
                continue

            shortfall_note = (
                f" Partial shortfall flagged: {match['shortfalls']}."
                if match["shortfalls"]
                else " 100% requested stock verified."
            )
            avoided_note = (
                f" Detoured around {', '.join(route['avoided_hazards'])}."
                if route["avoided_hazards"]
                else " Direct corridor clear."
            )
            fallback_reasoning = (
                f"Matched {supplier['name']} ({route['distance_km']} km, ETA {route['eta_minutes']}m) "
                f"using {vehicle['vehicle_code']}.{shortfall_note}{avoided_note}"
            )
            ai_reasoning, engine = self.generate_ai_summary(
                (
                    f"Summarize in 1 crisp operational sentence why dispatching {vehicle['vehicle_code']} from "
                    f"{supplier['name']} to {em['location_name']} ({em['priority']} {em['emergency_type']}) "
                    f"for {total_units} relief units over {route['distance_km']} km is optimal."
                ),
                fallback_reasoning,
            )

            cursor = conn.execute(
                """
                INSERT INTO allocations (
                    emergency_id, supplier_id, vehicle_id, allocated_items_json,
                    route_json, distance_km, eta_minutes, ai_reasoning,
                    status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending Approval', ?, ?)
                """,
                (
                    em_id,
                    int(supplier["id"]),
                    int(vehicle["id"]),
                    json.dumps(match["fulfilled"]),
                    json.dumps(route["waypoints"]),
                    route["distance_km"],
                    route["eta_minutes"],
                    f"[{engine}] {ai_reasoning}",
                    now_iso,
                    now_iso,
                ),
            )
            alloc_id = cursor.lastrowid
            create_notification(
                conn,
                "Approval Required",
                "High" if em["priority"] in ("High", "Critical") else "Info",
                f"AI Dispatch Proposal #{alloc_id} Awaiting Approval",
                f"Coordinator Agent proposed sending {vehicle['vehicle_code']} from {supplier['name']} to {em['location_name']}.",
                em_id,
            )
            self.log(
                conn,
                f"Generated Allocation Proposal #{alloc_id} for emergency #{em_id} ({em['location_name']}); awaiting Admin approval.",
                level="INFO",
                emergency_id=em_id,
            )
            created_proposals.append(
                {
                    "allocation_id": alloc_id,
                    "emergency_id": em_id,
                    "supplier_name": supplier["name"],
                    "vehicle_code": vehicle["vehicle_code"],
                    "distance_km": route["distance_km"],
                    "eta_minutes": route["eta_minutes"],
                }
            )

        pending_approvals = conn.execute(
            "SELECT COUNT(*) FROM allocations WHERE status = 'Pending Approval'"
        ).fetchone()[0]
        self.update_state(
            conn,
            status="Coordinating" if pending_approvals > 0 else "Active",
            current_task=(
                f"Cycle complete: {len(created_proposals)} new proposals; {pending_approvals} awaiting Admin approval"
            ),
            metrics={
                "created_proposals": len(created_proposals),
                "pending_approvals": pending_approvals,
                "low_stock_warnings": len(supply_audit["low_stock"]),
            },
        )
        return {
            "created_proposals": created_proposals,
            "skipped": skipped,
            "pending_approvals": pending_approvals,
            "weather_high_risk_zones": weather_snapshot["high_risk_count"],
        }
