"""Dashboard summary metrics and overview widgets."""

from __future__ import annotations

import json
from fastapi import APIRouter, Depends

from ..auth import get_current_user
from ..database import get_db
from ..services.weather_service import get_weather_snapshot

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary")
def dashboard_summary(user: dict = Depends(get_current_user)) -> dict:
    with get_db() as conn:
        active_emergencies = conn.execute(
            "SELECT COUNT(*) FROM emergencies WHERE status != 'Resolved'"
        ).fetchone()[0]
        available_supplies = conn.execute(
            "SELECT COALESCE(SUM(quantity), 0) FROM supplies"
        ).fetchone()[0]
        active_vehicles = conn.execute(
            "SELECT COUNT(*) FROM vehicles WHERE status = 'In Transit'"
        ).fetchone()[0]
        pending_requests = conn.execute(
            "SELECT COUNT(*) FROM emergencies WHERE status = 'Pending'"
        ).fetchone()[0]
        completed_deliveries = conn.execute(
            "SELECT COUNT(*) FROM vehicles WHERE status = 'Delivered'"
        ).fetchone()[0]
        pending_approvals = conn.execute(
            "SELECT COUNT(*) FROM allocations WHERE status = 'Pending Approval'"
        ).fetchone()[0]
        low_stock_count = conn.execute(
            "SELECT COUNT(*) FROM supplies WHERE quantity <= min_threshold"
        ).fetchone()[0]
        unread_notifications = conn.execute(
            "SELECT COUNT(*) FROM notifications WHERE is_read = 0"
        ).fetchone()[0]

        recent_alerts = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM notifications ORDER BY id DESC LIMIT 6"
            ).fetchall()
        ]
        agents = []
        for r in conn.execute("SELECT * FROM agent_states ORDER BY agent_name").fetchall():
            d = dict(r)
            d["metrics"] = json.loads(d.pop("metrics_json") or "{}")
            agents.append(d)

    weather = get_weather_snapshot(force_refresh=False)

    return {
        "kpis": {
            "total_active_emergencies": active_emergencies,
            "available_relief_supplies": available_supplies,
            "active_delivery_vehicles": active_vehicles,
            "pending_relief_requests": pending_requests,
            "completed_deliveries": completed_deliveries,
            "pending_approvals": pending_approvals,
            "low_stock_count": low_stock_count,
            "unread_notifications": unread_notifications,
        },
        "recent_alerts": recent_alerts,
        "agents": agents,
        "weather_summary": {
            "source_summary": weather["source_summary"],
            "is_simulated": weather["is_simulated"],
            "high_risk_count": weather["high_risk_count"],
            "top_alerts": weather["alerts"][:4],
        },
        "user_role": user["role"],
    }
