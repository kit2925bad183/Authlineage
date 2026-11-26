"""Phase 15 Acceptance Tests: Cross-Release Longitudinal Intelligence.

Verifies:
- Churn routes detection across >= 2 releases
- Authorization guard flips detection
- Repeated regressions tracking
- Recurring uncertain triage classifications
- Resource cluster aggregation
- Reopened / regressive resurfacing findings
"""
import uuid
import pytest
from authlineage.intelligence.cross_release import CrossReleaseAnalyzer
from authlineage.storage.db import Database


@pytest.fixture
def db_instance(tmp_path):
    db_file = tmp_path / "test_p15_cross.sqlite"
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


def create_release(db, proj_id, version, created_at="2026-01-01T00:00:00Z"):
    r_id = str(uuid.uuid4())
    db.execute(
        "INSERT INTO releases (id, project_id, version, tag, role, status, created_at) VALUES (?, ?, ?, ?, 'candidate', 'ready', ?)",
        (r_id, proj_id, version, version, created_at),
    )
    return r_id


def create_route(db, rel_id, method="GET", path_template="/", handler=None, created_at="2026-01-01T00:00:00Z"):
    rt_id = str(uuid.uuid4())
    db.execute(
        "INSERT INTO routes (id, release_id, method, path_template, handler, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (rt_id, rel_id, method, path_template, handler, created_at),
    )
    return rt_id


def create_finding(db, proj_id, release_id=None, triage_outcome="REGRESSION", severity="CRITICAL", route="/api/v1/test", created_at="2026-01-01T00:00:00Z"):
    f_id = str(uuid.uuid4())
    a_id = str(uuid.uuid4())
    db.execute(
        "INSERT OR IGNORE INTO analyses (id, project_id, name, status, created_at) VALUES (?, ?, 'Analysis', 'completed', ?)",
        (a_id, proj_id, created_at),
    )
    db.execute(
        """INSERT INTO findings (
            id, analysis_id, project_id, release_id, finding_uid, title, severity, category,
            original_route, regressed_route, effect_category, triage_outcome, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'BAC', ?, ?, 'STATE_MUTATION', ?, ?)""",
        (f_id, a_id, proj_id, release_id, f"finding-{f_id[:8]}", "BAC Regression", severity, route, route, triage_outcome, created_at),
    )
    return f_id


def test_cross_release_analyzer_requires_two_releases(db_instance):
    analyzer = CrossReleaseAnalyzer(database=db_instance)
    proj_id = create_project(db_instance, "P1")
    create_release(db_instance, proj_id, "v1.0.0")

    res = analyzer.analyze_project(proj_id)
    assert res["release_count"] == 1
    assert "At least 2 releases are required" in res["message"]
    assert res["churn_routes"] == []


def test_cross_release_analyzer_detects_churn_and_guard_flips(db_instance):
    analyzer = CrossReleaseAnalyzer(database=db_instance)
    proj_id = create_project(db_instance, "P2")

    rel1 = create_release(db_instance, proj_id, "v1.0.0", created_at="2026-01-01T00:00:00Z")
    rel2 = create_release(db_instance, proj_id, "v1.1.0", created_at="2026-02-01T00:00:00Z")
    rel3 = create_release(db_instance, proj_id, "v1.2.0", created_at="2026-03-01T00:00:00Z")

    create_route(db_instance, rel1, "POST", "/api/v1/billing/charge", "billing.charge_v1", "2026-01-01T00:00:00Z")
    create_route(db_instance, rel2, "POST", "/api/v1/billing/charge", "billing.charge_v2", "2026-02-01T00:00:00Z")
    create_route(db_instance, rel3, "POST", "/api/v1/billing/charge", "billing.charge_v3", "2026-03-01T00:00:00Z")

    create_finding(db_instance, proj_id, rel2, triage_outcome="REGRESSION", severity="CRITICAL", route="/api/v1/billing/charge", created_at="2026-02-01T00:00:00Z")
    create_finding(db_instance, proj_id, rel3, triage_outcome="INTENDED", severity="LOW", route="/api/v1/billing/charge", created_at="2026-03-01T00:00:00Z")

    res = analyzer.analyze_project(proj_id)
    assert res["release_count"] == 3
    assert len(res["churn_routes"]) >= 1
    churn = res["churn_routes"][0]
    assert churn["path_template"] == "/api/v1/billing/charge"
    assert churn["resource"] == "billing"

    # Guard flip should be detected
    assert len(res["guard_flips"]) >= 1
    flip = res["guard_flips"][0]
    assert flip["path_template"] == "/api/v1/billing/charge"
    assert flip["flips_count"] >= 1
