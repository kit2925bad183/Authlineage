"""Integration test suite for controlled Wagtail integration (Phase 9 §8)."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal
from authlineage.execution.targets import InProcessTarget
from integrations.wagtail.fixtures import (
    create_wagtail_test_app,
    init_wagtail_db,
)


@pytest.fixture
def wagtail_env():
    temp_dir = Path(tempfile.mkdtemp(prefix="test_wagtail_env_"))
    v_db = str(temp_dir / "vuln.db")
    f_db = str(temp_dir / "fixed.db")

    init_wagtail_db(v_db)
    init_wagtail_db(f_db)

    app_v = create_wagtail_test_app("6.3.5", v_db)
    app_f = create_wagtail_test_app("6.3.6", f_db)

    yield {
        "target_v": InProcessTarget(app_v),
        "target_f": InProcessTarget(app_f),
    }


class TestWagtailIntegration:
    def test_01_wagtail_collection_privacy_bypass_in_vulnerable(self, wagtail_env):
        viewer = Principal(label="viewer", username="viewer", auth_kind=AuthKind.BASIC, secret="pass")
        target_v = wagtail_env["target_v"]

        obs = target_v.send("GET", "/api/v2/collections/1", principal=viewer)
        assert obs.status == 200
        assert "CANARY_WAGTAIL_DRAFT_5541" in obs.body_text

    def test_02_wagtail_collection_privacy_enforced_in_fixed(self, wagtail_env):
        viewer = Principal(label="viewer", username="viewer", auth_kind=AuthKind.BASIC, secret="pass")
        target_f = wagtail_env["target_f"]

        obs = target_f.send("GET", "/api/v2/collections/1", principal=viewer)
        assert obs.status == 403
        assert "Access restriction active" in obs.body_text

