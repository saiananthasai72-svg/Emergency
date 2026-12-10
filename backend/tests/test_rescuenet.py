"""End-to-end API and multi-agent verification tests for RescueNet AI."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile

import pytest
from fastapi.testclient import TestClient

from backend import config, database
from backend.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_rescuenet.db"
    monkeypatch.setattr(config, "DATABASE_PATH", db_file)
    monkeypatch.setattr(database, "DATABASE_PATH", db_file)
    database.init_db()
    with TestClient(app) as tc:
        yield tc


def _login(client: TestClient, email: str, password: str = "rescue123") -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_auth_and_rbac(client: TestClient):
    admin = _login(client, "admin@rescuenet.ai")
    supplier = _login(client, "supplier@rescuenet.ai")
    worker = _login(client, "worker@rescuenet.ai")

    assert admin["user"]["role"] == "Admin"
    assert supplier["user"]["role"] == "Supplier"
    assert worker["user"]["role"] == "Relief Worker"

    # Register a new relief worker
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Test Operator",
            "email": "operator@rescuenet.ai",
            "password": "password123",
            "role": "Relief Worker",
        },
    )
    assert reg.status_code == 201

    # Relief Worker cannot approve allocations
    forbidden = client.post(
        "/api/allocations/2/approve",
        json={"notes": "Trying as worker"},
        headers={"Authorization": f"Bearer {worker['access_token']}"},
    )
    assert forbidden.status_code == 403

    # Supplier cannot modify another depot's supply
    sup_forbidden = client.post(
        "/api/supplies",
        json={
            "supplier_id": 2,
            "category": "Food packets",
            "item_name": "Unauthorized Stock",
            "quantity": 100,
            "unit": "packets",
            "min_threshold": 20,
        },
        headers={"Authorization": f"Bearer {supplier['access_token']}"},
    )
    assert sup_forbidden.status_code == 403


def test_dashboard_weather_and_map(client: TestClient):
    admin = _login(client, "admin@rescuenet.ai")
    headers = {"Authorization": f"Bearer {admin['access_token']}"}

    dash = client.get("/api/dashboard/summary", headers=headers)
    assert dash.status_code == 200
    kpis = dash.json()["kpis"]
    assert kpis["total_active_emergencies"] >= 4
    assert kpis["available_relief_supplies"] > 0

    weather = client.get("/api/weather", headers=headers)
    assert weather.status_code == 200
    wdata = weather.json()
    assert len(wdata["zones"]) == 5
    assert "source_summary" in wdata

    map_res = client.get("/api/map/data", headers=headers)
    assert map_res.status_code == 200
    mdata = map_res.json()
    assert len(mdata["emergencies"]) >= 5
    assert len(mdata["suppliers"]) == 4
    assert len(mdata["hazards"]) >= 4
    assert len(mdata["vehicles"]) >= 6


def test_emergency_ai_allocation_approval_and_gps_simulation(client: TestClient):
    worker = _login(client, "worker@rescuenet.ai")
    admin = _login(client, "admin@rescuenet.ai")
    w_headers = {"Authorization": f"Bearer {worker['access_token']}"}
    a_headers = {"Authorization": f"Bearer {admin['access_token']}"}

    # 1. Relief worker submits a severe flood emergency
    em_resp = client.post(
        "/api/emergencies",
        json={
            "requester_name": "Paravur Flood Shelter",
            "location_name": "North Paravur, Ernakulam",
            "latitude": 10.145,
            "longitude": 76.228,
            "emergency_type": "Flood",
            "people_affected": 420,
            "required_supplies": {
                "Food packets": 100,
                "Drinking water": 80,
                "Medicines": 30,
            },
            "description": "Urgent water breach; families stranded on upper floors.",
        },
        headers=w_headers,
    )
    assert em_resp.status_code == 201, em_resp.text
    emergency = em_resp.json()["emergency"]
    assert emergency["priority"] == "Critical"

    # 2. Coordinator Agent generates allocation proposal
    prop_resp = client.post(
        f"/api/allocations/propose/{emergency['id']}",
        headers=a_headers,
    )
    assert prop_resp.status_code == 200, prop_resp.text
    created = prop_resp.json()["result"]["created_proposals"]
    assert len(created) == 1
    alloc_id = created[0]["allocation_id"]

    # 3. Running coordinator again for same emergency must prevent duplicate allocation
    dup_resp = client.post(
        f"/api/allocations/propose/{emergency['id']}",
        headers=a_headers,
    )
    assert dup_resp.status_code == 200
    assert len(dup_resp.json()["result"]["created_proposals"]) == 0
    assert "Duplicate prevented" in dup_resp.json()["result"]["skipped"][0]["reason"]

    # 4. Admin approves allocation -> deducts stock & dispatches vehicle
    app_resp = client.post(
        f"/api/allocations/{alloc_id}/approve",
        json={"notes": "Confirmed by Admin"},
        headers=a_headers,
    )
    assert app_resp.status_code == 200, app_resp.text

    # 5. Step simulated GPS multiple times until delivery completes
    for _ in range(4):
        step_resp = client.post("/api/vehicles/simulate/step", headers=a_headers)
        assert step_resp.status_code == 200
        assert step_resp.json()["is_simulated_gps"] is True

    # 6. Analytics & frontend SPA serving check
    ana = client.get("/api/analytics", headers=a_headers)
    assert ana.status_code == 200
    assert len(ana.json()["daily_operations"]) >= 7

    spa = client.get("/")
    assert spa.status_code == 200
    assert "RescueNet" in spa.text
