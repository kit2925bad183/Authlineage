"""Integration test suite for Docker environment checks and manifests (Phase 9 §3)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from docker.scripts.check_docker import check_docker_status

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class TestDockerIntegration:
    def test_01_check_docker_status(self):
        status = check_docker_status()
        assert isinstance(status, dict)
        assert "docker_available" in status
        assert "daemon_running" in status
        assert "cli_installed" in status

    def test_02_image_manifest_integrity(self):
        manifest_file = PROJECT_ROOT / "docker" / "manifests" / "image_manifest.json"
        assert manifest_file.exists()
        with open(manifest_file, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        assert manifest["schema_version"] == "1.0.0"
        assert len(manifest["images"]) >= 4

        apps = {img["app"] for img in manifest["images"]}
        assert "mlflow" in apps
        assert "wagtail" in apps

    def test_03_docker_compose_files_present(self):
        mlflow_compose = PROJECT_ROOT / "docker" / "mlflow" / "docker-compose.yml"
        wagtail_compose = PROJECT_ROOT / "docker" / "wagtail" / "docker-compose.yml"

        assert mlflow_compose.exists()
        assert wagtail_compose.exists()

