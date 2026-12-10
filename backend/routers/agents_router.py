"""AI Multi-Agent System status, activity logs, and manual coordination triggers."""

from __future__ import annotations

import json
from fastapi import APIRouter, Depends, Query

from ..ai_agents.coordinator_agent import CoordinatorAgent
from ..auth import get_current_user, require_roles
from ..database import get_db
from ..models import AgentRunRequest

router = APIRouter(prefix="/api/agents", tags=["AI Agents"])

_coordinator = CoordinatorAgent()


@router.get("")
def get_agents_overview(
    agent_name: str | None = Query(default=None),
    limit: int = Query(default=40, ge=5, le=200),
    _: dict = Depends(get_current_user),
) -> dict:
    with get_db() as conn:
        agents = []
        for r in conn.execute("SELECT * FROM agent_states ORDER BY agent_name").fetchall():
            d = dict(r)
            d["metrics"] = json.loads(d.pop("metrics_json") or "{}")
            agents.append(d)

        log_query = "SELECT * FROM agent_logs WHERE 1 = 1"
        params: list = []
        if agent_name:
            log_query += " AND agent_name = ?"
            params.append(agent_name)
        log_query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        logs = [dict(r) for r in conn.execute(log_query, params).fetchall()]

    return {"agents": agents, "logs": logs}


@router.post("/run")
def run_multi_agent_cycle(
    payload: AgentRunRequest | None = None,
    _: dict = Depends(require_roles("Admin", "Relief Worker")),
) -> dict:
    target_id = payload.emergency_id if payload else None
    with get_db() as conn:
        outcome = _coordinator.run_coordination_cycle(conn, target_emergency_id=target_id)
        agents = []
        for r in conn.execute("SELECT * FROM agent_states ORDER BY agent_name").fetchall():
            d = dict(r)
            d["metrics"] = json.loads(d.pop("metrics_json") or "{}")
            agents.append(d)
        logs = [
            dict(r)
            for r in conn.execute("SELECT * FROM agent_logs ORDER BY id DESC LIMIT 40").fetchall()
        ]
    return {"outcome": outcome, "agents": agents, "logs": logs}
