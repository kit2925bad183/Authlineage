"""Phase 15 Acceptance Tests: REST API Endpoints.

Verifies:
- /api/intelligence/cross-release
- /api/intelligence/graph
- /api/intelligence/risk/<finding_id> & batch
- /api/intelligence/evidence-quality/<finding_id>
- /api/intelligence/context/<finding_id>
- /api/intelligence/assistant/query
- /api/intelligence/recommendations/<finding_id>
- /api/intelligence/search
- /api/intelligence/notes (GET, POST)
- /api/intelligence/evidence-reviews (POST)
- /api/intelligence/links (GET, POST)
"""
import json
import uuid
import pytest
from authlineage.api.app import create_app
from authlineage.storage.db import db


@pytest.fixture
def client(tmp_path):
    app = create_app({"TESTING": True})
    with app.test_client() as c:
        yield c


def test_api_intelligence_endpoints(client):
    proj_id = str(uuid.uuid4())
    rel1 = str(uuid.uuid4())
    rel2 = str(uuid.uuid4())
    now = "2026-01-01T00:00:00Z"

    db.execute(
        "INSERT INTO projects (id, name, slug, framework, created_at, updated_at) VALUES (?, 'API Test Proj', ?, 'flask', ?, ?)",
        (proj_id, f"api-test-{proj_id[:8]}", now, now),
    )
    db.execute(
        "INSERT INTO releases (id, project_id, version, tag, role, status, created_at) VALUES (?, ?, 'v1.0.0', 'v1.0.0', 'candidate', 'ready', ?)",
        (rel1, proj_id, now),
    )
    db.execute(
        "INSERT INTO releases (id, project_id, version, tag, role, status, created_at) VALUES (?, ?, 'v2.0.0', 'v2.0.0', 'candidate', 'ready', ?)",
        (rel2, proj_id, now),
    )

    rt_id = str(uuid.uuid4())
    db.execute(
        "INSERT INTO routes (id, release_id, method, path_template, handler, created_at) VALUES (?, ?, 'DELETE', '/api/v1/accounts/{id}', 'accounts.delete', ?)",
        (rt_id, rel2, now),
    )

    f_id = str(uuid.uuid4())
    a_id = str(uuid.uuid4())
    db.execute(
        "INSERT OR IGNORE INTO analyses (id, project_id, name, status, created_at) VALUES (?, ?, 'Analysis', 'completed', ?)",
        (a_id, proj_id, now),
    )
    ev_data = {"type": "http_probe", "baseline_status": 403, "candidate_status": 204, "principal": "admin_p1"}
    db.execute(
        """INSERT INTO findings (
            id, analysis_id, project_id, release_id, finding_uid, title, severity, category,
            original_route, regressed_route, effect_category, triage_outcome, evidence_json, created_at
        ) VALUES (?, ?, ?, ?, ?, 'Accounts Delete Regression', 'CRITICAL', 'BAC', 'DELETE /api/v1/accounts/{id}', 'DELETE /api/v1/accounts/{id}', 'STATE_MUTATION', 'REGRESSION', ?, ?)""",
        (f_id, a_id, proj_id, rel2, f"finding-{f_id[:8]}", json.dumps(ev_data), now),
    )

    # 1. Cross-release
    r = client.get(f"/api/intelligence/cross-release?project_id={proj_id}")
    assert r.status_code == 200
    assert "release_count" in r.get_json()

    # 2. Graph
    r = client.get(f"/api/intelligence/graph?project_id={proj_id}")
    assert r.status_code == 200
    assert "nodes" in r.get_json()
    assert "edges" in r.get_json()

    # 3. Risk scoring
    r = client.get(f"/api/intelligence/risk/{f_id}")
    assert r.status_code == 200
    risk_data = r.get_json()
    assert risk_data["score"] >= 0.0
    assert "level" in risk_data

    # Batch risk scoring
    r = client.post("/api/intelligence/risk/batch", json={"finding_ids": [f_id]})
    assert r.status_code == 200
    assert len(r.get_json()["results"]) == 1

    # 4. Evidence quality
    r = client.get(f"/api/intelligence/evidence-quality/{f_id}")
    assert r.status_code == 200
    assert "overall_score" in r.get_json()
    assert "quality_band" in r.get_json()

    # 5. Context
    r = client.get(f"/api/intelligence/context/{f_id}?project_id={proj_id}")
    assert r.status_code == 200
    assert "finding" in r.get_json()

    # 6. Assistant query
    r = client.post("/api/intelligence/assistant/query", json={
        "finding_id": f_id,
        "query": "Why was this marked as a regression?",
        "project_id": proj_id,
    })
    assert r.status_code == 200
    resp_data = r.get_json()
    assert "REGRESSION" in resp_data["answer"]
    assert len(resp_data["citations"]) >= 1

    # 7. Recommendations
    r = client.get(f"/api/intelligence/recommendations/{f_id}")
    assert r.status_code == 200
    assert len(r.get_json()["recommendations"]) >= 1

    # 8. NL Search
    r = client.post("/api/intelligence/search", json={
        "project_id": proj_id,
        "query": "critical regressions in accounts",
    })
    assert r.status_code == 200
    assert r.get_json()["total_matches"] >= 1

    # 9. Investigation Notes
    r = client.post("/api/intelligence/notes", json={
        "finding_id": f_id,
        "author_email": "security@company.com",
        "note_text": "Confirmed route missing tenant permission check in controller.",
    })
    assert r.status_code == 201
    assert "id" in r.get_json()

    r = client.get(f"/api/intelligence/notes?finding_id={f_id}")
    assert r.status_code == 200
    assert len(r.get_json()["notes"]) >= 1

    # 10. Evidence Reviews
    r = client.post("/api/intelligence/evidence-reviews", json={
        "evidence_id": f"ev-{f_id[:8]}",
        "finding_id": f_id,
        "reviewer_email": "lead@company.com",
        "status": "verified",
        "notes": "Verified against production replay logs.",
    })
    assert r.status_code == 201

    # 11. Finding Links
    f2 = str(uuid.uuid4())
    db.execute(
        """INSERT INTO findings (
            id, analysis_id, project_id, finding_uid, title, severity, category,
            original_route, regressed_route, effect_category, triage_outcome, created_at
        ) VALUES (?, ?, ?, ?, 'Accounts View', 'HIGH', 'BAC', 'GET /api/v1/accounts', 'GET /api/v1/accounts', 'NO_EFFECT', 'REGRESSION', ?)""",
        (f2, a_id, proj_id, f"finding-{f2[:8]}", now),
    )
    r = client.post("/api/intelligence/links", json={
        "project_id": proj_id,
        "source_finding_id": f_id,
        "target_finding_id": f2,
        "link_type": "shares_handler",
        "notes": "Both endpoints handled by AccountsController.",
        "verified": True,
    })
    assert r.status_code == 201

    r = client.get(f"/api/intelligence/links?finding_id={f_id}")
    assert r.status_code == 200
    assert len(r.get_json()["links"]) >= 1
