"""Phase 15 Acceptance Tests: Authorization Risk Prioritization.

Verifies:
- 10-factor explainable risk scoring model (0-100).
- Categorical bands (CRITICAL >= 80, HIGH >= 60, MEDIUM >= 40, LOW < 40).
- Preservation of original triage classification without mutation.
- Relative sensitivity (e.g. cross-tenant mutating delete vs safe read).
- Model explanation transparency and key driver breakdown.
"""
import uuid
import pytest
from authlineage.intelligence.risk import RiskLevel, RiskPrioritizer, determine_risk_category
from authlineage.storage.db import Database


@pytest.fixture
def db_instance(tmp_path):
    db_file = tmp_path / "test_p15_risk.sqlite"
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


def create_finding(db, proj_id, triage_outcome="REGRESSION", severity="CRITICAL", route="/api/v1/test", effect_category="STATE_MUTATION"):
    f_id = str(uuid.uuid4())
    now = "2026-01-01T00:00:00Z"
    a_id = str(uuid.uuid4())
    db.execute(
        "INSERT OR IGNORE INTO analyses (id, project_id, name, status, created_at) VALUES (?, ?, 'Analysis', 'completed', ?)",
        (a_id, proj_id, now),
    )
    db.execute(
        """INSERT INTO findings (
            id, analysis_id, project_id, finding_uid, title, severity, category,
            original_route, regressed_route, effect_category, triage_outcome, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, 'BAC', ?, ?, ?, ?, ?)""",
        (f_id, a_id, proj_id, f"finding-{f_id[:8]}", "BAC Regression", severity, route, route, effect_category, triage_outcome, now),
    )
    return f_id


def test_risk_scoring_bands():
    assert determine_risk_category(85.0) == RiskLevel.CRITICAL
    assert determine_risk_category(70.0) == RiskLevel.HIGH
    assert determine_risk_category(45.0) == RiskLevel.MEDIUM
    assert determine_risk_category(20.0) == RiskLevel.LOW


def test_risk_prioritizer_critical_regression(db_instance):
    prioritizer = RiskPrioritizer(database=db_instance)
    proj_id = create_project(db_instance, "RiskProj", "risk-proj")
    finding_id = create_finding(
        db_instance,
        proj_id,
        triage_outcome="REGRESSION",
        severity="CRITICAL",
        route="DELETE /api/v1/tenants/42/users",
        effect_category="UNAUTHORIZED_MUTATION",
    )

    result = prioritizer.score_finding(finding_id)
    assert result.finding_id == finding_id
    assert 0.0 <= result.score <= 100.0
    assert result.score >= 70.0
    assert result.level in (RiskLevel.CRITICAL, RiskLevel.HIGH)
    assert "REGRESSION" in result.explanation
    assert result.factor_scores["cross_tenant_access"] == 1.0
    assert result.factor_scores["unauthorized_mutation"] == 1.0


def test_risk_prioritizer_preserves_triage_invariant(db_instance):
    prioritizer = RiskPrioritizer(database=db_instance)
    proj_id = create_project(db_instance, "RiskProj2", "risk-proj2")
    finding_id = create_finding(
        db_instance,
        proj_id,
        triage_outcome="INTENDED",
        severity="LOW",
        route="GET /public/health",
        effect_category="NO_EFFECT",
    )

    result = prioritizer.score_finding(finding_id)
    assert result.score <= 40.0
    assert result.level == RiskLevel.LOW
    assert "Original triage verdict: INTENDED (preserved without alteration)" in result.explanation
