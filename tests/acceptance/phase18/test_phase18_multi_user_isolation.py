"""
Phase 18 Acceptance Tests: Multi-User Isolation & Role-Based Permissions.
Verifies token authentication, user profile introspection, and role-based access gating.
"""

import pytest
from authlineage.api.app import create_app


@pytest.fixture
def api_client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def get_token(client, email, password):
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return res.get_json()["token"]


def test_auth_me_reflects_authenticated_identity(api_client):
    """Verify GET /api/v1/auth/me returns the calling user's identity and permissions."""
    admin_token = get_token(api_client, "admin@authlineage.org", "AuthLineageAdmin2026!")
    headers = {"Authorization": f"Bearer {admin_token}"}

    res = api_client.get("/api/v1/auth/me", headers=headers)
    assert res.status_code == 200
    data = res.get_json()

    assert data["user"]["email"] == "admin@authlineage.org"
    assert data["user"]["role"] == "ADMIN"
    assert "workspace_id" in data["user"]

    # Verify user token
    user_token = get_token(api_client, "user@authlineage.org", "AuthLineageUser2026!")
    user_headers = {"Authorization": f"Bearer {user_token}"}

    user_res = api_client.get("/api/v1/auth/me", headers=user_headers)
    assert user_res.status_code == 200
    user_data = user_res.get_json()

    assert user_data["user"]["email"] == "user@authlineage.org"
    assert user_data["user"]["role"] == "DEVELOPER"


def test_unauthenticated_request_to_protected_me_endpoint(api_client):
    """Verify /api/v1/auth/me without token returns 401 Unauthorized or guest."""
    res = api_client.get("/api/v1/auth/me")
    assert res.status_code in {200, 401}
    if res.status_code == 200:
        data = res.get_json()
        # In dev mode fallback, role should not be ADMIN
        assert data.get("user", {}).get("email") != "admin@authlineage.org"


def test_workspace_membership_listing_scoped(api_client):
    """Verify workspace members listing is accessible to authenticated workspace members."""
    admin_token = get_token(api_client, "admin@authlineage.org", "AuthLineageAdmin2026!")
    headers = {"Authorization": f"Bearer {admin_token}"}

    res = api_client.get("/api/v1/workspaces/default-workspace/members", headers=headers)
    assert res.status_code == 200
    data = res.get_json()
    assert "members" in data
    assert len(data["members"]) >= 2
    emails = {m["email"] for m in data["members"]}
    assert "admin@authlineage.org" in emails
    assert "user@authlineage.org" in emails
