"""
Phase 17 Acceptance Tests: Real-World Application Evaluation & Cryptographic Evidence Store.
Verifies authentic evaluations across Flask, Django, MLflow, Wagtail and content-addressed SHA-256 evidence.
"""

import json
from pathlib import Path
import pytest
from authlineage.storage.store import ContentAddressedStore

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
INTEGRATION_MATRIX_PATH = REPO_ROOT / "experiments" / "integrations" / "combined" / "integration_matrix.json"
INTEGRATION_SUMMARY_PATH = REPO_ROOT / "experiments" / "integrations" / "combined" / "integration_summary.json"
EVIDENCE_STORE_PATH = REPO_ROOT / "experiments" / "integrations" / "evidence_store"


@pytest.fixture
def integration_data():
    assert INTEGRATION_MATRIX_PATH.exists(), f"Missing integration matrix at {INTEGRATION_MATRIX_PATH}"
    with open(INTEGRATION_MATRIX_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def integration_summary():
    assert INTEGRATION_SUMMARY_PATH.exists(), f"Missing integration summary at {INTEGRATION_SUMMARY_PATH}"
    with open(INTEGRATION_SUMMARY_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def test_real_application_coverage(integration_data):
    """Verify that all 4 target web applications were evaluated."""
    integrations = integration_data["integrations"]
    assert len(integrations) == 4, "Must evaluate exactly 4 target applications"
    app_names = [item["app_name"] for item in integrations]
    assert any("Flask" in name for name in app_names), "Acme Vault (Flask) must be present"
    assert any("Django" in name for name in app_names), "Acme Publisher (Django) must be present"
    assert any("MLflow" in name for name in app_names), "MLflow must be present"
    assert any("Wagtail" in name for name in app_names), "Wagtail must be present"


def test_real_application_test_metrics(integration_summary):
    """Verify overall test execution metrics across real applications."""
    assert integration_summary["status"] == "COMPLETED"
    assert integration_summary["integrations_count"] == 4
    assert integration_summary["passed_tests"] == 15, "15 real application tests must have passed"
    assert integration_summary["failed_tests"] == 0, "Zero tests must have failed unexpectedly"
    assert integration_summary["blocked_tests"] == 2, "Exactly 2 tests blocked by environment (Docker daemon offline)"


def test_flask_and_django_end_to_end_tested(integration_data):
    """Verify live HTTP socket evaluations succeeded 100% on Flask and Django."""
    integrations = {item["integration_id"]: item for item in integration_data["integrations"]}
    flask_app = integrations["integration-flask-001"]
    django_app = integrations["integration-django-001"]

    assert flask_app["status"] == "END_TO_END_TESTED"
    assert flask_app["passed_tests"] == 6
    assert flask_app["failed_tests"] == 0

    assert django_app["status"] == "END_TO_END_TESTED"
    assert django_app["passed_tests"] == 5
    assert django_app["failed_tests"] == 0


def test_evidence_store_cryptographic_integrity():
    """Verify that every stored evidence JSON file matches its SHA-256 content address."""
    assert EVIDENCE_STORE_PATH.exists(), f"Evidence store path {EVIDENCE_STORE_PATH} must exist"
    evidence_files = list(EVIDENCE_STORE_PATH.glob("**/*.json"))
    assert len(evidence_files) >= 35, f"Expected at least 35 evidence files, found {len(evidence_files)}"

    store = ContentAddressedStore(EVIDENCE_STORE_PATH)
    for file_path in evidence_files:
        content_hash = file_path.stem
        assert store.verify(content_hash), f"Cryptographic integrity failed for record {content_hash}"
        envelope = store.get(content_hash)
        assert envelope.get("content_hash") == content_hash
        assert "record" in envelope
        assert "provenance" in envelope
