"""Integration test suite for controlled MLflow integration (Phase 9 §6)."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal
from authlineage.execution.targets import InProcessTarget
from docker.scripts.check_docker import check_docker_status
from integrations.mlflow.fixtures import (
    create_mlflow_test_app,
    init_mlflow_db,
)


@pytest.fixture
def mlflow_env():
    temp_dir = Path(tempfile.mkdtemp(prefix="test_mlflow_env_"))
    v_db = str(temp_dir / "vuln.db")
    f_db = str(temp_dir / "fixed.db")

    init_mlflow_db(v_db)
    init_mlflow_db(f_db)

    app_v = create_mlflow_test_app("3.10.1", v_db)
    app_f = create_mlflow_test_app("3.11.1", f_db)

    yield {
        "target_v": InProcessTarget(app_v),
        "target_f": InProcessTarget(app_f),
    }


class TestMlflowIntegration:
    def test_01_mlflow_experiment_canary_leak_in_vulnerable(self, mlflow_env):
        unauth = Principal(label="unauth", username="unauth", auth_kind=AuthKind.BASIC, secret="pass")
        target_v = mlflow_env["target_v"]

        obs = target_v.send("GET", "/api/2.0/mlflow/experiments/get?experiment_id=exp-001", principal=unauth)
        assert obs.status == 200
        assert "CANARY_MLFLOW_WEIGHTS_9281" in obs.body_text

    def test_02_mlflow_experiment_read_blocked_in_fixed(self, mlflow_env):
        unauth = Principal(label="unauth", username="unauth", auth_kind=AuthKind.BASIC, secret="pass")
        target_f = mlflow_env["target_f"]

        obs = target_f.send("GET", "/api/2.0/mlflow/experiments/get?experiment_id=exp-001", principal=unauth)
        assert obs.status == 403
        assert "PERMISSION_DENIED" in obs.body_text

    def test_03_docker_availability_reporting(self):
        status = check_docker_status()
        assert "daemon_running" in status
        assert "cli_installed" in status

