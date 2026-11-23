"""End-to-end integration workflow and REST API test suite (Phase 9 §11, §13)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from authlineage.api.app import create_app
from authlineage.integrations.runner import IntegrationRunner

PROJECT_ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def client():
    app = create_app({"TESTING": True})
    with app.test_client() as c:
        yield c


class TestPhase9EndToEndWorkflow:
    def test_01_integration_runner_matrix_generation(self, tmp_path):
        runner = IntegrationRunner(output_dir=str(tmp_path / "integrations"))
        matrix = runner.run_all_integrations()

        assert "totals" in matrix
        assert matrix["totals"]["passed_tests"] >= 15
        assert matrix["totals"]["failed_tests"] == 0

        # Check combined output files exist
        matrix_file = tmp_path / "integrations" / "combined" / "integration_matrix.json"
        summary_file = tmp_path / "integrations" / "combined" / "integration_summary.json"
        assert matrix_file.exists()
        assert summary_file.exists()

    def test_02_api_list_integrations(self, client):
        resp = client.get("/api/v1/integrations")
        assert resp.status_code == 200
        data = resp.json
        assert "integrations" in data
        assert "count" in data
        assert data["count"] >= 4

    def test_03_api_integrations_matrix(self, client):
        resp = client.get("/api/v1/integrations/matrix")
        assert resp.status_code == 200
        data = resp.json
        assert "docker_status" in data
        assert "totals" in data

    def test_04_api_integration_detail_flask(self, client):
        resp = client.get("/api/v1/integrations/integration-flask-001")
        assert resp.status_code == 200
        data = resp.json
        assert data["app_name"] == "Acme Document Vault (Flask)"
        assert data["status"] == "END_TO_END_TESTED"

    def test_05_api_integration_environments(self, client):
        resp = client.get("/api/v1/integrations/integration-flask-001/environments")
        assert resp.status_code == 200
        data = resp.json
        assert "environments" in data
        assert len(data["environments"]) > 0

    def test_06_api_integration_observations(self, client):
        resp = client.get("/api/v1/integrations/integration-flask-001/observations")
        assert resp.status_code == 200
        data = resp.json
        assert "observations" in data
        assert len(data["observations"]) >= 6

    def test_07_api_integration_evidence(self, client):
        resp = client.get("/api/v1/integrations/integration-flask-001/evidence")
        assert resp.status_code == 200
        data = resp.json
        assert "evidence" in data
        assert len(data["evidence"]) >= 6

    def test_08_api_integration_report(self, client):
        resp = client.get("/api/v1/integrations/integration-flask-001/report")
        assert resp.status_code == 200
        data = resp.json
        assert "summary" in data
        assert "observations" in data
        assert "routes" in data

