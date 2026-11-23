"""Integration test suite for the real Django application (Phase 9 §7)."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest
from django.test import Client, override_settings

from authlineage.adapters.django_wagtail import DjangoWagtailAdapter
from authlineage.execution.database_state import DatabaseSnapshotManager
from integrations.django_app import setup_django
from integrations.django_app.database import init_django_db
from integrations.django_app.urls_fixed import urlpatterns as django_fixed_urls
from integrations.django_app.urls_vulnerable import urlpatterns as django_vuln_urls
from integrations.django_app.views_fixed import set_db_path as set_fixed_db
from integrations.django_app.views_vulnerable import set_db_path as set_vuln_db


@pytest.fixture
def django_test_env():
    setup_django()
    temp_dir = Path(tempfile.mkdtemp(prefix="test_django_env_"))
    v_db = str(temp_dir / "vuln.db")
    f_db = str(temp_dir / "fixed.db")

    init_django_db(v_db)
    init_django_db(f_db)

    set_vuln_db(v_db)
    set_fixed_db(f_db)

    snap_v = DatabaseSnapshotManager(v_db)
    snap_f = DatabaseSnapshotManager(f_db)

    yield {
        "v_db": v_db,
        "f_db": f_db,
        "snap_v": snap_v,
        "snap_f": snap_f,
    }

    snap_v.cleanup()
    snap_f.cleanup()


class TestDjangoIntegration:
    def test_01_django_route_extraction(self):
        setup_django()
        adapter = DjangoWagtailAdapter(urlpatterns=django_vuln_urls)
        routes = adapter.extract_routes()
        paths = {r.path_template for r in routes}

        assert any("health" in p for p in paths)
        assert any("articles/{article_id}" in p for p in paths)
        assert any("staff/audit" in p for p in paths)

    def test_02_django_bola_cross_tenant_read(self, django_test_env):
        client = Client()
        # Bob (Tenant B) reads Alice's article art-a1 (Tenant A) in vulnerable release
        response = client.get(
            "/api/v1/articles/art-a1/",
            HTTP_X_USER="bob",
            HTTP_AUTHORIZATION="Basic Ym9iOnBhc3M=",
        )
        assert response.status_code == 200
        data = response.json()
        assert "CANARY_DJANGO_ALPHA_7721" in data["canary_token"]

    @override_settings(ROOT_URLCONF="integrations.django_app.urls_fixed")
    def test_03_django_object_level_permission_fixed(self, django_test_env):
        client = Client()
        # In fixed release, cross-tenant access is blocked with 403 Forbidden
        response = client.get(
            "/api/v1/articles/art-a1/",
            HTTP_X_USER="bob",
            HTTP_AUTHORIZATION="Basic Ym9iOnBhc3M=",
        )
        assert response.status_code == 403

    @override_settings(ROOT_URLCONF="integrations.django_app.urls_fixed")
    def test_04_django_staff_audit_permission_enforcement(self, django_test_env):
        client = Client()
        # Normal user denied access to staff audit
        resp_normal = client.get(
            "/api/v1/staff/audit/",
            HTTP_X_USER="normal_user",
        )
        assert resp_normal.status_code == 403

        # Staff user granted access
        resp_staff = client.get(
            "/api/v1/staff/audit/",
            HTTP_X_USER="staff_user",
        )
        assert resp_staff.status_code == 200

