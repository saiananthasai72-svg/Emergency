"""Supply Agent: Evaluates regional inventory and matches optimal suppliers."""

from __future__ import annotations

import sqlite3
from typing import Any

from ..services.geo_service import haversine_km
from .base import BaseAgent


class SupplyAgent(BaseAgent):
    name = "Supply Agent"
    role_title = "Inventory & Depot Matcher"

    def scan_inventory(self, conn: sqlite3.Connection) -> dict[str, Any]:
        rows = conn.execute(
            """
            SELECT s.*, sup.name AS supplier_name
            FROM supplies s
            JOIN suppliers sup ON sup.id = s.supplier_id
            """
        ).fetchall()
        low_stock = [dict(r) for r in rows if r["quantity"] <= r["min_threshold"]]
        total_units = sum(int(r["quantity"]) for r in rows)

        status = "Alert" if low_stock else "Active"
        task = (
            f"Monitoring {total_units} total units across {len(rows)} SKU lines; {len(low_stock)} low-stock alerts"
        )
        self.update_state(
            conn,
            status=status,
            current_task=task,
            metrics={"total_units": total_units, "low_stock_alerts": len(low_stock)},
        )
        if low_stock:
            summary = "; ".join(f"{i['item_name']} at {i['supplier_name']} ({i['quantity']})" for i in low_stock[:3])
            self.log(conn, f"Low-stock warning: {summary}", level="WARN")
        return {"total_units": total_units, "low_stock": low_stock}

    def match_supplier(
        self,
        conn: sqlite3.Connection,
        emergency: dict[str, Any],
        required_items: dict[str, int],
    ) -> dict[str, Any] | None:
        """
        Find the nearest operational supplier that can fulfill the requested categories
        without creating stock shortages, accounting for already-reserved Pending Approvals.
        """
        suppliers = conn.execute(
            "SELECT * FROM suppliers WHERE status = 'Operational'"
        ).fetchall()

        # Calculate quantities already reserved by Pending Approval allocations
        reserved_rows = conn.execute(
            "SELECT supplier_id, allocated_items_json FROM allocations WHERE status = 'Pending Approval'"
        ).fetchall()
        import json

        reserved_by_supplier: dict[int, dict[str, int]] = {}
        for r in reserved_rows:
            sid = int(r["supplier_id"])
            reserved_by_supplier.setdefault(sid, {})
            for cat, qty in json.loads(r["allocated_items_json"] or "{}").items():
                reserved_by_supplier[sid][cat] = reserved_by_supplier[sid].get(cat, 0) + int(qty)

        candidates: list[dict[str, Any]] = []
        for sup in suppliers:
            sid = int(sup["id"])
            stock_rows = conn.execute(
                "SELECT category, SUM(quantity) AS total_qty FROM supplies WHERE supplier_id = ? GROUP BY category",
                (sid,),
            ).fetchall()
            available_by_cat: dict[str, int] = {
                row["category"]: int(row["total_qty"] or 0) - reserved_by_supplier.get(sid, {}).get(row["category"], 0)
                for row in stock_rows
            }

            fulfilled: dict[str, int] = {}
            shortfalls: dict[str, int] = {}
            for cat, req_qty in required_items.items():
                req = max(0, int(req_qty))
                if req == 0:
                    continue
                avail = max(0, available_by_cat.get(cat, 0))
                if avail >= req:
                    fulfilled[cat] = req
                else:
                    if avail > 0:
                        fulfilled[cat] = avail
                    shortfalls[cat] = req - avail

            if not fulfilled:
                continue

            dist_km = haversine_km(
                float(sup["latitude"]),
                float(sup["longitude"]),
                float(emergency["latitude"]),
                float(emergency["longitude"]),
            )
            fulfillment_ratio = sum(fulfilled.values()) / max(1, sum(required_items.values()))
            # Score balances full stock coverage heavily, then proximity
            score = fulfillment_ratio * 1000.0 - dist_km
            candidates.append(
                {
                    "supplier": dict(sup),
                    "fulfilled": fulfilled,
                    "shortfalls": shortfalls,
                    "fulfillment_ratio": round(fulfillment_ratio, 2),
                    "distance_km": round(dist_km, 2),
                    "score": score,
                }
            )

        if not candidates:
            self.log(
                conn,
                f"No regional depot has available stock for emergency #{emergency['id']} ({emergency['location_name']}).",
                level="ALERT",
                emergency_id=int(emergency["id"]),
            )
            return None

        best = max(candidates, key=lambda c: c["score"])
        self.log(
            conn,
            (
                f"Matched {best['supplier']['name']} ({best['distance_km']} km away, "
                f"{int(best['fulfillment_ratio'] * 100)}% stock coverage) for emergency #{emergency['id']}."
            ),
            level="INFO" if not best["shortfalls"] else "WARN",
            emergency_id=int(emergency["id"]),
        )
        return best
