"""End-to-end API, auth, Vercel entrypoint, and multi-agent verification tests for RescueNet AI."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.index import app as vercel_app
from backend import config, database
from backend.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_rescuenet.db"
    monkeypatch.setattr(config, "DATABASE_PATH", db_file)
    monkeypatch.setattr(database, "DATABASE_PATH", db_file)
    monkeypatch.setattr(database, "_INITIALIZED_DB_PATH", None)
    database.init_db()
    with TestClient(app) as tc:
        yield tc


def _login(client: TestClient, email: str, password: str = "rescue123") -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_auth_login_register_session_and_rbac(client: TestClient):
    # All 3 demo roles
    admin = _login(client, "admin@rescuenet.ai")
    supplier = _login(client, "supplier@rescuenet.ai")
    worker = _login(client, "worker@rescuenet.ai")

    assert admin["user"]["role"] == "Admin"
    assert supplier["user"]["role"] == "Supplier"
    assert worker["user"]["role"] == "Relief Worker"

    # Wrong password returns 401
    bad_pw = client.post(
        "/api/auth/login",
        json={"email": "admin@rescuenet.ai", "password": "wrong-password"},
    )
    assert bad_pw.status_code == 401

    # Session check (/api/auth/me) works and invalid token returns 401
    me_ok = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {admin['access_token']}"},
    )
    assert me_ok.status_code == 200
    assert me_ok.json()["user"]["email"] == "admin@rescuenet.ai"

    me_bad = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid.token.value"},
    )
    assert me_bad.status_code == 401

    # Register a new relief worker & prevent duplicate email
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
    dup = client.post(
        "/api/auth/register",
        json={
            "name": "Duplicate Operator",
            "email": "operator@rescuenet.ai",
            "password": "password123",
            "role": "Relief Worker",
        },
    )
    assert dup.status_code == 409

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


def test_all_core_endpoints_and_vercel_entrypoint(client: TestClient):
    admin = _login(client, "admin@rescuenet.ai")
    headers = {"Authorization": f"Bearer {admin['access_token']}"}

    for path in (
        "/api/health",
        "/api/dashboard/summary",
        "/api/weather",
        "/api/map/data",
        "/api/agents",
        "/api/supplies",
        "/api/suppliers",
        "/api/vehicles",
        "/api/emergencies",
        "/api/allocations",
        "/api/analytics",
        "/api/notifications",
    ):
        res = client.get(path, headers=headers)
        assert res.status_code == 200, f"GET {path} failed: {res.text}"

    dash = client.get("/api/dashboard/summary", headers=headers).json()
    assert len(dash["agents"]) == 6
    assert dash["kpis"]["total_active_emergencies"] >= 4

    # Verify Vercel api/index.py exports the working FastAPI app
    with TestClient(vercel_app) as vclient:
        health = vclient.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"


def test_emergency_ai_allocation_approval_and_gps_simulation(client: TestClient):
    worker = _login(client, "worker@rescuenet.ai")
    admin = _login(client, "admin@rescuenet.ai")
    w_headers = {"Authorization": f"Bearer {worker['access_token']}"}
    a_headers = {"Authorization": f"Bearer {admin['access_token']}"}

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

    prop_resp = client.post(
        f"/api/allocations/propose/{emergency['id']}",
        headers=a_headers,
    )
    assert prop_resp.status_code == 200, prop_resp.text
    created = prop_resp.json()["result"]["created_proposals"]
    assert len(created) == 1
    alloc_id = created[0]["allocation_id"]

    dup_resp = client.post(
        f"/api/allocations/propose/{emergency['id']}",
        headers=a_headers,
    )
    assert dup_resp.status_code == 200
    assert len(dup_resp.json()["result"]["created_proposals"]) == 0
    assert "Duplicate prevented" in dup_resp.json()["result"]["skipped"][0]["reason"]

    app_resp = client.post(
        f"/api/allocations/{alloc_id}/approve",
        json={"notes": "Confirmed by Admin"},
        headers=a_headers,
    )
    assert app_resp.status_code == 200, app_resp.text

    for _ in range(4):
        step_resp = client.post("/api/vehicles/simulate/step", headers=a_headers)
        assert step_resp.status_code == 200
        assert step_resp.json()["is_simulated_gps"] is True

    spa = client.get("/")
    assert spa.status_code == 200
    assert "RescueNet" in spa.text
