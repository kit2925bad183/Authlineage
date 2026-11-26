"""Phase 16 Acceptance Tests: 5-Tier RBAC, Permissions, and Cross-Workspace Isolation."""
import pytest
import time
from authlineage.security.rbac import (
    WorkspaceRole,
    Permission,
    ROLE_LEVELS,
    check_role_meets_min,
    check_role_has_permission,
    get_permissions_for_role,
)
from authlineage.security.auth import register_user, login_user, authenticate_token
from authlineage.storage.db import db, _utcnow


def test_role_hierarchy_and_permissions():
    assert ROLE_LEVELS["VIEWER"] < ROLE_LEVELS["DEVELOPER"]
    assert ROLE_LEVELS["DEVELOPER"] < ROLE_LEVELS["SECURITY_ANALYST"]
    assert ROLE_LEVELS["SECURITY_ANALYST"] < ROLE_LEVELS["ADMIN"]
    assert ROLE_LEVELS["ADMIN"] < ROLE_LEVELS["OWNER"]

    # VIEWER checks
    assert check_role_has_permission("VIEWER", Permission.VIEW_FINDINGS) is True
    assert check_role_has_permission("VIEWER", Permission.VIEW_REPORTS) is True
    assert check_role_has_permission("VIEWER", Permission.RUN_ANALYSIS) is False
    assert check_role_has_permission("VIEWER", Permission.MANAGE_MEMBERS) is False

    # DEVELOPER checks
    assert check_role_has_permission("DEVELOPER", Permission.VIEW_ROUTES) is True
    assert check_role_has_permission("DEVELOPER", Permission.TRIGGER_PROBE) is True
    assert check_role_has_permission("DEVELOPER", Permission.TRIAGE_FINDING) is False

    # SECURITY_ANALYST checks
    assert check_role_has_permission("SECURITY_ANALYST", Permission.RUN_ANALYSIS) is True
    assert check_role_has_permission("SECURITY_ANALYST", Permission.TRIAGE_FINDING) is True
    assert check_role_has_permission("SECURITY_ANALYST", Permission.MANAGE_MEMBERS) is False

    # ADMIN checks
    assert check_role_has_permission("ADMIN", Permission.MANAGE_MEMBERS) is True
    assert check_role_has_permission("ADMIN", Permission.TRIGGER_BACKUP) is True
    assert check_role_has_permission("ADMIN", Permission.DELETE_WORKSPACE) is False

    # OWNER checks
    assert check_role_has_permission("OWNER", Permission.DELETE_WORKSPACE) is True
    assert check_role_has_permission("OWNER", Permission.TRANSFER_OWNERSHIP) is True


def test_cross_workspace_scoping_and_isolation():
    ws_a = f"ws-alpha-{int(time.time()*1000)}"
    ws_b = f"ws-beta-{int(time.time()*1000)}"

    # Register User A in Workspace Alpha
    user_a, _ = register_user(
        email=f"alice_{int(time.time()*1000)}@alpha.io",
        password="AliceSecurePassword#1",
        full_name="Alice Alpha",
        workspace_id=ws_a,
        role="ADMIN",
    )

    # Register User B in Workspace Beta
    user_b, _ = register_user(
        email=f"bob_{int(time.time()*1000)}@beta.io",
        password="BobSecurePassword#1",
        full_name="Bob Beta",
        workspace_id=ws_b,
        role="DEVELOPER",
    )

    # Verify workspace memberships in DB
    members_a = db.fetchall("SELECT * FROM workspace_members WHERE workspace_id = ?;", (ws_a,))
    members_b = db.fetchall("SELECT * FROM workspace_members WHERE workspace_id = ?;", (ws_b,))

    assert len(members_a) == 1
    assert members_a[0]["email"] == user_a["email"]
    assert members_a[0]["role"] == "ADMIN"

    assert len(members_b) == 1
    assert members_b[0]["email"] == user_b["email"]
    assert members_b[0]["role"] == "DEVELOPER"

    # User B must not appear in Workspace A
    user_b_in_a = db.fetchone("SELECT * FROM workspace_members WHERE workspace_id = ? AND user_id = ?;", (ws_a, user_b["id"]))
    assert user_b_in_a is None
