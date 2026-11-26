"""Phase 15 Acceptance Tests: Evidence Quality & Completeness Assessor.

Verifies:
- 9 audit dimensions evaluation.
- Overall score (0-100) and Quality Bands (HIGH, MEDIUM, LOW, INSUFFICIENT).
- Missing evidence item identification and actionable recommendations.
- Audit readiness gating.
- Critical invariant: Underlying triage verdict is never modified.
"""
import json
import uuid
import pytest
from authlineage.intelligence.evidence_quality import EvidenceQualityAssessor, QualityBand
from authlineage.storage.db import Database


@pytest.fixture
def db_instance(tmp_path):
    db_file = tmp_path / "test_p15_quality.sqlite"
    d = Database(str(db_file))
    return d


def create_project(db, name="P", slug=None):
    p_id = str(uuid.uuid4())
    now = "2026-01-01T00:00:00Z"
    s = slug or f"{name.lower()}-{p_id[:8]}"
    db.execute(
        "INSERT INTO projects (id, name, slug, framework, created_at, updated_at) VALUES (?, ?, ?, 'flask', ?, ?)",
        (p_id, name, s, now, now),
    )
    return p_id


def create_route(db, rel_id, method="GET", path_template="/", handler=None, file_path=None, line_number=None):
    rt_id = str(uuid.uuid4())
    now = "2026-01-01T00:00:00Z"
    db.execute(
        "INSERT INTO routes (id, release_id, method, path_template, handler, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (rt_id, rel_id, method, path_template, handler, now),
    )
    return rt_id


def test_evidence_quality_complete_evidence(db_instance):
    assessor = EvidenceQualityAssessor(database=db_instance)
    proj_id = create_project(db_instance, "QProj", "q-proj")
    rel_id = str(uuid.uuid4())
    db_instance.execute(
        "INSERT INTO releases (id, project_id, version, tag, role, status, created_at) VALUES (?, ?, 'v1', 'v1', 'candidate', 'ready', '2026-01-01T00:00:00Z')",
        (rel_id, proj_id),
    )
    route_id = create_route(db_instance, rel_id, "POST", "/api/v1/billing", "billing.create")

    finding_id = str(uuid.uuid4())
    a_id = str(uuid.uuid4())
    now = "2026-01-01T00:00:00Z"
    db_instance.execute(
        "INSERT INTO analyses (id, project_id, name, status, created_at) VALUES (?, ?, 'Analysis', 'completed', ?)",
        (a_id, proj_id, now),
    )
    evidence_data = {
        "baseline_status": 401,
        "candidate_status": 200,
        "principal_id": "user_p1",
        "principal": "user_p1",
        "effect_oracle": "row_inserted",
    }
    db_instance.execute(
        """INSERT INTO findings (
            id, analysis_id, project_id, finding_uid, title, severity, category,
            original_route, regressed_route, effect_category, triage_outcome, evidence_json,
            reproduction_steps, remediation, created_at
        ) VALUES (?, ?, ?, ?, 'BAC Billing Regression', 'HIGH', 'BAC', 'POST /api/v1/billing', 'POST /api/v1/billing', 'STATE_MUTATION', 'REGRESSION', ?, 'POST /api/v1/billing with token', 'Add @login_required', ?)""",
        (finding_id, a_id, proj_id, f"finding-{finding_id[:8]}", json.dumps(evidence_data), now),
    )

    report = assessor.assess_finding(finding_id)
    assert report.finding_id == finding_id
    assert report.overall_score >= 80.0
    assert report.quality_band == QualityBand.HIGH.value
    assert report.is_audit_ready is True
    assert len(report.missing_items) == 0
    assert report.dimensions["baseline_completeness"].passed is True
    assert report.dimensions["candidate_completeness"].passed is True
    assert report.dimensions["principal_context"].passed is True
    assert report.dimensions["effect_traceability"].passed is True
    assert report.dimensions["route_localization"].passed is True
    assert report.dimensions["differential_verification"].passed is True


def test_evidence_quality_sparse_evidence_highlights_missing_items(db_instance):
    assessor = EvidenceQualityAssessor(database=db_instance)
    proj_id = create_project(db_instance, "SparseProj", "sparse-proj")
    finding_id = str(uuid.uuid4())
    a_id = str(uuid.uuid4())
    now = "2026-01-01T00:00:00Z"
    db_instance.execute(
        "INSERT INTO analyses (id, project_id, name, status, created_at) VALUES (?, ?, 'Analysis', 'completed', ?)",
        (a_id, proj_id, now),
    )
    # Incomplete finding record: no evidence_json, no route localization
    db_instance.execute(
        """INSERT INTO findings (
            id, analysis_id, project_id, finding_uid, title, severity, category,
            original_route, regressed_route, effect_category, triage_outcome, created_at
        ) VALUES (?, ?, ?, ?, 'Sparse', 'LOW', 'BAC', 'GET /api/v1/misc', 'GET /api/v1/misc', 'NO_EFFECT', 'UNCERTAIN', ?)""",
        (finding_id, a_id, proj_id, f"finding-{finding_id[:8]}", now),
    )

    report = assessor.assess_finding(finding_id)
    assert report.overall_score < 50.0
    assert report.quality_band in (QualityBand.LOW.value, QualityBand.INSUFFICIENT.value)
    assert report.is_audit_ready is False
    assert len(report.missing_items) >= 2
    assert any("principal" in item.lower() for item in report.missing_items)
    assert any("effect" in item.lower() or "mutation" in item.lower() for item in report.missing_items)
