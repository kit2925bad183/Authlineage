"""
Phase 18 Acceptance Tests: Demo Accounts & Multi-User Authentication Configuration.
Verifies demo config endpoint, seeded credentials, password verification, and configuration toggles.
"""

import pytest
from authlineage.api.app import create_app
from authlineage.config import config


@pytest.fixture
def api_client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_demo_config_endpoint_contract(api_client):
    """Verify GET /api/v1/auth/demo-config returns status, accounts, and role hints."""
    res = api_client.get("/api/v1/auth/demo-config")
    assert res.status_code == 200
    data = res.get_json()

    assert "demo_mode" in data
    assert "accounts" in data
    assert isinstance(data["accounts"], list)
    assert len(data["accounts"]) == 2

    emails = {acc["email"] for acc in data["accounts"]}
    assert "admin@authlineage.org" in emails
    assert "user@authlineage.org" in emails

    admin_acc = next(acc for acc in data["accounts"] if acc["email"] == "admin@authlineage.org")
    assert admin_acc["role"].upper() == "ADMIN"
    assert "Administrator" in admin_acc["role_label"]
    assert "AuthLineageAdmin2026!" in admin_acc["password_hint"]

    user_acc = next(acc for acc in data["accounts"] if acc["email"] == "user@authlineage.org")
    assert user_acc["role_code"].upper() == "DEVELOPER"
    assert "Developer" in user_acc["role_label"] or "Engineer" in user_acc["role_label"]
    assert "AuthLineageUser2026!" in user_acc["password_hint"]


def test_demo_admin_login_success(api_client):
    """Verify demo admin can authenticate and receive a valid JWT token with ADMIN role."""
    res = api_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@authlineage.org", "password": "AuthLineageAdmin2026!"},
    )
    assert res.status_code == 200
    data = res.get_json()

    assert "token" in data
    assert "user" in data
    assert data["user"]["email"] == "admin@authlineage.org"
    assert data["user"]["role"] == "ADMIN"
    assert "trigger_backup" in data.get("permissions", [])


def test_demo_user_login_success(api_client):
    """Verify demo user can authenticate and receive a valid JWT token with DEVELOPER role."""
    res = api_client.post(
        "/api/v1/auth/login",
        json={"email": "user@authlineage.org", "password": "AuthLineageUser2026!"},
    )
    assert res.status_code == 200
    data = res.get_json()

    assert "token" in data
    assert "user" in data
    assert data["user"]["email"] == "user@authlineage.org"
    assert data["user"]["role"] == "DEVELOPER"
    assert "view_routes" in data.get("permissions", [])
    assert "trigger_backup" not in data.get("permissions", [])


def test_demo_login_invalid_password_rejected(api_client):
    """Verify invalid password attempt fails with 401 Unauthorized."""
    res = api_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@authlineage.org", "password": "WrongPassword123!"},
    )
    assert res.status_code == 401
    data = res.get_json()
    assert "error" in data
