"""Integration service managing real-world application test results (Phase 9 §13)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from authlineage.storage.store import ContentAddressedStore

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INTEGRATIONS_DIR = PROJECT_ROOT / "experiments" / "integrations"


class IntegrationService:
    """Service retrieving real-world application integration records and evidence."""

    def __init__(self, integrations_dir: Optional[Path] = None) -> None:
        self.integrations_dir = integrations_dir or DEFAULT_INTEGRATIONS_DIR
        self.evidence_store = ContentAddressedStore(self.integrations_dir / "evidence_store")

    def get_matrix(self) -> Dict[str, Any]:
        """Returns the consolidated integration matrix across all application suites."""
        matrix_path = self.integrations_dir / "combined" / "integration_matrix.json"
        if not matrix_path.exists():
            return {
                "timestamp": None,
                "docker_status": {"docker_available": False, "daemon_running": False},
                "integrations": [],
                "totals": {"total_tests": 0, "passed_tests": 0, "failed_tests": 0, "blocked_tests": 0},
            }
        with open(matrix_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def list_integrations(self) -> List[Dict[str, Any]]:
        """Lists high-level summary descriptors for all tested applications."""
        matrix = self.get_matrix()
        return matrix.get("integrations", [])

    def _resolve_app_dir(self, integration_id: str) -> Optional[Path]:
        """Maps an integration_id (or app name) to its filesystem directory."""
        key = integration_id.lower()
        if "flask" in key:
            d = self.integrations_dir / "flask"
        elif "django" in key:
            d = self.integrations_dir / "django"
        elif "mlflow" in key:
            d = self.integrations_dir / "mlflow"
        elif "wagtail" in key:
            d = self.integrations_dir / "wagtail"
        else:
            return None
        return d if d.exists() else None

    def get_integration(self, integration_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves summary report for a specific integration suite."""
        app_dir = self._resolve_app_dir(integration_id)
        if not app_dir:
            return None
        summary_path = app_dir / "summary.json"
        if not summary_path.exists():
            return None
        with open(summary_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def get_environments(self, integration_id: str) -> Optional[List[Dict[str, Any]]]:
        """Returns environment details (runtime, framework, sandbox targets) for the suite."""
        summary = self.get_integration(integration_id)
        if not summary:
            return None
        return [
            {
                "integration_id": summary.get("integration_id"),
                "app_name": summary.get("app_name"),
                "framework": summary.get("framework"),
                "execution_mode": summary.get("execution_mode"),
                "vuln_release": summary.get("app_version_vuln"),
                "fixed_release": summary.get("app_version_fixed"),
                "status": summary.get("status"),
                "supported_features": summary.get("supported_features", []),
                "limitations": summary.get("limitations", []),
            }
        ]

    def get_observations(self, integration_id: str) -> Optional[List[Dict[str, Any]]]:
        """Retrieves raw observations recorded during integration test probing."""
        app_dir = self._resolve_app_dir(integration_id)
        if not app_dir:
            return None
        obs_path = app_dir / "observations.json"
        if not obs_path.exists():
            return []
        with open(obs_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def get_routes(self, integration_id: str) -> Optional[List[Dict[str, Any]]]:
        """Retrieves extracted application route inventory."""
        app_dir = self._resolve_app_dir(integration_id)
        if not app_dir:
            return None
        routes_path = app_dir / "routes.json"
        if not routes_path.exists():
            return []
        with open(routes_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def get_evidence(self, integration_id: str) -> Optional[List[Dict[str, Any]]]:
        """Retrieves content-addressed evidence records with secrets redacted."""
        obs = self.get_observations(integration_id)
        if obs is None:
            return None
        evidence_list = []
        for o in obs:
            ev_id = o.get("evidence_id")
            if ev_id:
                try:
                    record = self.evidence_store.get(ev_id)
                    evidence_list.append({
                        "evidence_id": ev_id,
                        "test_id": o.get("test_id"),
                        "record": record,
                    })
                except Exception:
                    evidence_list.append({"evidence_id": ev_id, "test_id": o.get("test_id"), "error": "NotFound"})
        return evidence_list

    def get_report(self, integration_id: str) -> Optional[Dict[str, Any]]:
        """Returns consolidated end-to-end report combining summary, observations, and routes."""
        summary = self.get_integration(integration_id)
        if not summary:
            return None
        obs = self.get_observations(integration_id)
        routes = self.get_routes(integration_id)
        return {
            "summary": summary,
            "observations": obs,
            "routes": routes,
            "total_observations": len(obs) if obs else 0,
        }

