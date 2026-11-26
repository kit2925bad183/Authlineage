"""Phase 16 Acceptance Tests: Enterprise REST APIs (Health, Readiness, Metrics, Auth, Workspaces)."""
import pytest
import json
import time
from authlineage.api.app import create_app
from authlineage.storage.db import db


@pytest.fixture
def client():
    app = create_app({"TESTING": True})
    with app.test_client() as c:
        yield c


def test_health_liveness_and_readiness_endpoints(client):
    # Liveness
    live_resp = client.get("/api/health/live")
    assert live_resp.status_code == 200
    live_json = live_resp.get_json()
    assert live_json["status"] == "alive"

    # Readiness
    ready_resp = client.get("/api/health/ready")
    assert ready_resp.status_code == 200
    ready_json = ready_resp.get_json()
    assert ready_json["status"] == "ready"
    assert ready_json["applied_migrations"] >= 6
    assert ready_json["worker_pool"]["status"] == "healthy"


def test_system_telemetry_metrics_endpoint(client):
    resp = client.get("/api/v1/system/metrics")
    assert resp.status_code == 200
    m = resp.get_json()
    assert m["status"] == "ok"
    assert "findings_telemetry" in m
    assert "workers" in m
    assert "database" in m


def test_auth_registration_login_and_me_flow(client):
    email = f"api_user_{int(time.time()*1000)}@enterprise.io"
    password = "UserComplexPassword#123"

    # 1. Register
    reg_resp = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "API Tester",
        "role": "SECURITY_ANALYST",
    })
    assert reg_resp.status_code == 201
    reg_data = reg_resp.get_json()
    assert reg_data["user"]["email"] == email

    # 2. Login
    login_resp = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": password,
    })
    assert login_resp.status_code == 200
    login_data = login_resp.get_json()
    token = login_data["token"]
    assert token.startswith("al_sess_")
    assert "run_analysis" in login_data["permissions"]

    # 3. GET /api/v1/auth/me using Bearer token
    me_resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    me_data = me_resp.get_json()
    assert me_data["user"]["email"] == email
    assert me_data["user"]["role"] == "SECURITY_ANALYST"
    assert me_data["user"]["is_authenticated"] is True

    # 4. Logout
    logout_resp = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert logout_resp.status_code == 200


def test_workspace_membership_management_endpoints(client):
    ws_id = "default-workspace"
    new_member_email = f"teammate_{int(time.time()*1000)}@enterprise.io"

    # Add member
    add_resp = client.post(f"/api/v1/workspaces/{ws_id}/members", json={
        "email": new_member_email,
        "role": "DEVELOPER",
    })
    assert add_resp.status_code == 201
    add_data = add_resp.get_json()
    mem_id = add_data["member_id"]

    # List members
    list_resp = client.get(f"/api/v1/workspaces/{ws_id}/members")
    assert list_resp.status_code == 200
    members = list_resp.get_json()["members"]
    assert any(m["email"] == new_member_email for m in members)

    # Change role to SECURITY_ANALYST
    patch_resp = client.patch(f"/api/v1/workspaces/{ws_id}/members/{mem_id}", json={
        "role": "SECURITY_ANALYST",
    })
    assert patch_resp.status_code == 200

    # Remove member
    del_resp = client.delete(f"/api/v1/workspaces/{ws_id}/members/{mem_id}")
    assert del_resp.status_code == 200


def test_system_backups_and_dr_endpoints(client):
    # List backups
    list_resp = client.get("/api/v1/system/backups")
    assert list_resp.status_code == 200
    assert "backups" in list_resp.get_json()

    # Trigger backup
    create_resp = client.post("/api/v1/system/backups")
    assert create_resp.status_code == 201
    backup_path = create_resp.get_json()["path"]

    # Verify backup
    verify_resp = client.post("/api/v1/system/backups/verify", json={"path": backup_path})
    assert verify_resp.status_code == 200
    assert verify_resp.get_json()["valid"] is True

    # Automated DR test
    dr_resp = client.post("/api/v1/system/backups/dr-test")
    assert dr_resp.status_code == 200
    assert dr_resp.get_json()["success"] is True
