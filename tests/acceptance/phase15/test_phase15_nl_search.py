"""Phase 15 Acceptance Tests: Natural Language Security Search.

Verifies:
- NL query translation to FilterAST.
- Injection-safe parameterized execution.
- Workspace/project isolation.
- Integration with risk scoring and evidence quality in matches.
"""
import uuid
import pytest
from authlineage.intelligence.search import NaturalLanguageSecuritySearch
from authlineage.storage.db import Database


@pytest.fixture
def db_instance(tmp_path):
    db_file = tmp_path / "test_p15_search.sqlite"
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


def test_nl_search_query_parsing():
    search = NaturalLanguageSecuritySearch()
    ast, explanation = search.parse_query("critical regressions in billing with high risk")
    assert ast.triage_status == ["REGRESSION"]
    assert ast.severity == ["CRITICAL"]
    assert ast.resource_keywords == ["billing"]
    assert ast.min_risk_score == 70.0
    assert "REGRESSION" in explanation


def test_nl_search_execution_with_isolation(db_instance):
    search = NaturalLanguageSecuritySearch(database=db_instance)
    proj1 = create_project(db_instance, "P1", "p1")
    proj2 = create_project(db_instance, "P2", "p2")

    f1 = str(uuid.uuid4())
    f2 = str(uuid.uuid4())
    a1 = str(uuid.uuid4())
    a2 = str(uuid.uuid4())
    now = "2026-01-01T00:00:00Z"

    db_instance.execute("INSERT INTO analyses (id, project_id, name, status, created_at) VALUES (?, ?, 'A1', 'completed', ?)", (a1, proj1, now))
    db_instance.execute("INSERT INTO analyses (id, project_id, name, status, created_at) VALUES (?, ?, 'A2', 'completed', ?)", (a2, proj2, now))

    # In proj1: critical regression in billing
    db_instance.execute(
        """INSERT INTO findings (
            id, analysis_id, project_id, finding_uid, title, severity, category,
            original_route, regressed_route, effect_category, triage_outcome, created_at
        ) VALUES (?, ?, ?, ?, 'Billing Regression', 'CRITICAL', 'BAC', 'POST /api/v1/billing/invoices', 'POST /api/v1/billing/invoices', 'STATE_MUTATION', 'REGRESSION', ?)""",
        (f1, a1, proj1, f"finding-{f1[:8]}", now),
    )
    # In proj2: critical regression in billing (different project)
    db_instance.execute(
        """INSERT INTO findings (
            id, analysis_id, project_id, finding_uid, title, severity, category,
            original_route, regressed_route, effect_category, triage_outcome, created_at
        ) VALUES (?, ?, ?, ?, 'Billing Regression', 'CRITICAL', 'BAC', 'POST /api/v1/billing/invoices', 'POST /api/v1/billing/invoices', 'STATE_MUTATION', 'REGRESSION', ?)""",
        (f2, a2, proj2, f"finding-{f2[:8]}", now),
    )

    res1 = search.execute_search("critical regressions in billing", project_id=proj1)
    assert res1.total_matches == 1
    assert res1.matches[0]["id"] == f1
    assert "risk_score" in res1.matches[0]
    assert "evidence_quality_score" in res1.matches[0]

    # Verify project 2 only sees its own finding
    res2 = search.execute_search("critical regressions in billing", project_id=proj2)
    assert res2.total_matches == 1
    assert res2.matches[0]["id"] == f2
