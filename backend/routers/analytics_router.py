"""Analytics and operational reporting endpoints."""

from __future__ import annotations

import json
from fastapi import APIRouter, Depends

from ..auth import get_current_user
from ..config import SUPPLY_CATEGORIES
from ..database import get_db

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("")
def get_analytics(_: dict = Depends(get_current_user)) -> dict:
    with get_db() as conn:
        # 1. Supplies distributed by category (from Approved + Completed allocations)
        distributed_by_cat: dict[str, int] = {cat: 0 for cat in SUPPLY_CATEGORIES}
        for row in conn.execute(
            "SELECT allocated_items_json FROM allocations WHERE status IN ('Approved', 'Completed')"
        ).fetchall():
            items = json.loads(row["allocated_items_json"] or "{}")
            for cat, qty in items.items():
                distributed_by_cat[cat] = distributed_by_cat.get(cat, 0) + int(qty)

        # Available stock by category
        available_by_cat: dict[str, int] = {cat: 0 for cat in SUPPLY_CATEGORIES}
        for row in conn.execute(
            "SELECT category, SUM(quantity) AS total_qty FROM supplies GROUP BY category"
        ).fetchall():
            available_by_cat[row["category"]] = int(row["total_qty"] or 0)

        # 2. Emergency requests by priority & location
        priority_counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
        for row in conn.execute(
            "SELECT priority, COUNT(*) AS cnt FROM emergencies GROUP BY priority"
        ).fetchall():
            priority_counts[row["priority"]] = int(row["cnt"])

        location_counts = [
            {"location": r["location_name"], "count": int(r["cnt"]), "people_affected": int(r["people"] or 0)}
            for r in conn.execute(
                "SELECT location_name, COUNT(*) AS cnt, SUM(people_affected) AS people FROM emergencies GROUP BY location_name ORDER BY people DESC"
            ).fetchall()
        ]

        # 3. Deliveries completed vs pending
        vehicle_counts = {"Pending": 0, "In Transit": 0, "Delivered": 0}
        for row in conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM vehicles GROUP BY status"
        ).fetchall():
            vehicle_counts[row["status"]] = int(row["cnt"])

        # 4. Daily relief operations timeline
        daily_ops = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM daily_operations ORDER BY op_date ASC"
            ).fetchall()
        ]

    return {
        "supplies_distributed": distributed_by_cat,
        "supplies_available": available_by_cat,
        "requests_by_priority": priority_counts,
        "deliveries_status": vehicle_counts,
        "emergency_locations": location_counts,
        "daily_operations": daily_ops,
    }
