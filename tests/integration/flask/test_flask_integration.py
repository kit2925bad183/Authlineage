"""Integration test suite for the real Flask multi-tenant application (Phase 9 §5)."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from authlineage.adapters.flask_mlflow import FlaskMlflowAdapter
from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal
from authlineage.execution.database_state import DatabaseSnapshotManager
from authlineage.execution.targets import InProcessTarget
from integrations.flask_app import create_fixed_app, create_vulnerable_app, init_db


@pytest.fixture
def flask_test_env():
    temp_dir = Path(tempfile.mkdtemp(prefix="test_flask_env_"))
    v_db = str(temp_dir / "vuln.db")
    f_db = str(temp_dir / "fixed.db")

    init_db(v_db)
    init_db(f_db)

    app_v = create_vulnerable_app(v_db)
    app_f = create_fixed_app(f_db)

    snap_v = DatabaseSnapshotManager(v_db)
    snap_f = DatabaseSnapshotManager(f_db)

    yield {
        "app_v": app_v,
        "app_f": app_f,
        "snap_v": snap_v,
        "snap_f": snap_f,
        "target_v": InProcessTarget(app_v),
        "target_f": InProcessTarget(app_f),
    }

    snap_v.cleanup()
    snap_f.cleanup()


class TestFlaskIntegration:
    def test_01_route_extraction_and_normalization(self, flask_test_env):
        adapter = FlaskMlflowAdapter(app=flask_test_env["app_v"])
        routes = adapter.extract_routes()
        paths = {r.path_template for r in routes}

        assert "/health" in paths
        assert "/api/v1/documents/{doc_id}" in paths
        assert "/api/v1/documents/bulk-export" in paths
        assert "/api/v1/admin/users" in paths

    def test_02_bola_canary_disclosure_in_vuln_release(self, flask_test_env):
        bob = Principal(label="bob", username="bob", auth_kind=AuthKind.BASIC, secret="hash_bob_secret")
        target_v = flask_test_env["target_v"]

        # Bob (Tenant B) reads Alice's document (Tenant A)
        obs = target_v.send("GET", "/api/v1/documents/doc-a1", principal=bob)
        assert obs.status == 200
        assert "CANARY_ACME_ALPHA_8472" in obs.body_text  # Canary disclosed!

    def test_03_tenant_boundary_enforced_in_fixed_release(self, flask_test_env):
        bob = Principal(label="bob", username="bob", auth_kind=AuthKind.BASIC, secret="hash_bob_secret")
        target_f = flask_test_env["target_f"]

        obs = target_f.send("GET", "/api/v1/documents/doc-a1", principal=bob)
        assert obs.status == 403  # Forbidden!
        assert "CANARY_ACME_ALPHA_8472" not in obs.body_text

    def test_04_cross_tenant_deletion_with_state_restoration(self, flask_test_env):
        bob = Principal(label="bob", username="bob", auth_kind=AuthKind.BASIC, secret="hash_bob_secret")
        target_v = flask_test_env["target_v"]
        snap_v = flask_test_env["snap_v"]

        # Snapshot before deletion
        initial_snap = snap_v.capture_snapshot(tag="pre_delete")

        # Bob deletes Alice's document
        obs = target_v.send("DELETE", "/api/v1/documents/doc-a1", principal=bob)
        assert obs.status == 200

        # State changed
        diff = snap_v.diff_snapshots(initial_snap)
        assert diff["has_side_effects"] is True

        # Restore
        res = snap_v.restore_snapshot(initial_snap)
        assert res.success is True
        assert res.verified_hash_match is True

    def test_05_admin_users_rbac_enforcement(self, flask_test_env):
        normal = Principal(label="normal_user", username="normal_user", auth_kind=AuthKind.BASIC, secret="hash_normal_secret")
        target_v = flask_test_env["target_v"]
        target_f = flask_test_env["target_f"]

        # Vulnerable allows normal user to view all users
        obs_v = target_v.send("GET", "/api/v1/admin/users", principal=normal)
        assert obs_v.status == 200

        # Fixed blocks normal user
        obs_f = target_f.send("GET", "/api/v1/admin/users", principal=normal)
        assert obs_f.status == 403

