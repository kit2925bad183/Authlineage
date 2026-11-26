"""
Phase 17 Acceptance Tests: Release Candidate API & Open-Source Artifact Packaging.
Verifies release readiness endpoints, root documentation, licenses, and Phase 17 specs.
"""

from pathlib import Path
import pytest
from authlineage.api.app import create_app

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent


@pytest.fixture
def api_client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_release_readiness_endpoint(api_client):
    """Verify GET /api/v1/release-readiness endpoint contract and status."""
    res = api_client.get("/api/v1/release-readiness")
    assert res.status_code == 200
    data = res.get_json()

    assert data["release_version"] == "1.0.0-rc1"
    assert data["overall_status"] == "READY_FOR_RELEASE"
    assert data["independent_review_status"] == "INDEPENDENT_REVIEW_PENDING"

    summary = data["summary"]
    assert summary["total_criteria"] == 10
    assert summary["passed"] == 9
    assert summary["pending"] == 1
    assert summary["failed"] == 0

    criteria = data["criteria"]
    assert len(criteria) == 10
    for crit in criteria:
        assert "id" in crit
        assert "name" in crit
        assert "status" in crit
        assert "report" in crit
        assert "details" in crit
        assert crit["status"] in {"PASS", "PENDING", "PARTIAL", "FAIL"}


def test_root_documentation_suite_present():
    """Verify all required release candidate root documentation files exist."""
    required_files = [
        "INSTALLATION.md",
        "LICENSE",
        "CITATION.cff",
        "CHANGELOG.md",
        "README.md",
        "CONTRIBUTING.md",
        "SECURITY.md",
    ]
    for filename in required_files:
        filepath = REPO_ROOT / filename
        assert filepath.exists(), f"Missing required root release file: {filename}"
        assert filepath.stat().st_size > 50, f"File {filename} is suspiciously small or empty"


def test_license_content_valid():
    """Verify LICENSE file contains standard open-source declarations."""
    license_path = REPO_ROOT / "LICENSE"
    content = license_path.read_text(encoding="utf-8")
    assert "Apache License" in content or "MIT License" in content
    assert "Copyright" in content


def test_citation_metadata_valid():
    """Verify CITATION.cff adheres to Citation File Format."""
    citation_path = REPO_ROOT / "CITATION.cff"
    content = citation_path.read_text(encoding="utf-8")
    assert "cff-version:" in content
    assert "title:" in content
    assert "version: 1.0.0-rc1" in content


def test_phase17_documentation_suite_complete():
    """Verify all 11 Phase 17 audit and research documentation reports exist."""
    expected_docs = [
        "PHASE17_FORENSIC_AUDIT.md",
        "RESEARCH_SPECIFICATION.md",
        "CONTROLLED_EXPERIMENT_REPORT.md",
        "STATISTICAL_VALIDATION.md",
        "REAL_APPLICATION_EVALUATION.md",
        "REAL_WORLD_FINDING_VERIFICATION.md",
        "INDEPENDENT_REVIEW_PACKAGE.md",
        "FINAL_SECURITY_VALIDATION.md",
        "PERFORMANCE_EVALUATION.md",
        "USER_ACCEPTANCE_REPORT.md",
        "RESEARCH_ARTIFACT_GUIDE.md",
        "RELEASE_CANDIDATE_CHECKLIST.md",
    ]
    phase17_dir = REPO_ROOT / "docs" / "phase17"
    assert phase17_dir.exists(), "docs/phase17 directory must exist"
    for doc in expected_docs:
        doc_path = phase17_dir / doc
        assert doc_path.exists(), f"Missing Phase 17 document: {doc}"
        assert doc_path.stat().st_size > 100, f"Document {doc} is suspiciously small"
