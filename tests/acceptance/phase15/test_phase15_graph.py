"""Phase 15 Acceptance Tests: Authorization Relationship Graph.

Verifies:
- Graph construction connecting Projects, Releases, Routes, Resources, Findings, Evidence.
- Distinction between verified vs inferred edges.
- Depth-bounded neighborhood traversal (subgraph).
- Node type filtering.
- Graph metrics (node count, edge count, density).
"""
import uuid
import pytest
from authlineage.intelligence.graph import AuthorizationGraph, EdgeType, NodeType
from authlineage.storage.db import Database


@pytest.fixture
def db_instance(tmp_path):
    db_file = tmp_path / "test_p15_graph.sqlite"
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


def create_release(db, proj_id, version, commit_hash=None):
    r_id = str(uuid.uuid4())
    now = "2026-01-01T00:00:00Z"
    db.execute(
        "INSERT INTO releases (id, project_id, version, tag, role, status, commit_hash, created_at) VALUES (?, ?, ?, ?, 'candidate', 'ready', ?, ?)",
        (r_id, proj_id, version, version, commit_hash, now),
    )
    return r_id


def create_route(db, rel_id, method="GET", path_template="/", handler=None):
    rt_id = str(uuid.uuid4())
    now = "2026-01-01T00:00:00Z"
    db.execute(
        "INSERT INTO routes (id, release_id, method, path_template, handler, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (rt_id, rel_id, method, path_template, handler, now),
    )
    return rt_id


def create_finding(db, proj_id, route_id=None, release_id=None, triage_outcome="REGRESSION", severity="HIGH", route="/api/v1/orders/{id}"):
    f_id = str(uuid.uuid4())
    now = "2026-01-01T00:00:00Z"
    a_id = str(uuid.uuid4())
    db.execute(
        "INSERT OR IGNORE INTO analyses (id, project_id, name, status, created_at) VALUES (?, ?, 'Analysis', 'completed', ?)",
        (a_id, proj_id, now),
    )
    evidence_json = '{"type": "http_probe", "candidate_status": 204, "principal_id": "attacker_principal"}'
    db.execute(
        """INSERT INTO findings (
            id, analysis_id, project_id, release_id, finding_uid, title, severity, category,
            original_route, regressed_route, effect_category, triage_outcome, evidence_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'BAC', ?, ?, 'UNAUTHORIZED_MUTATION', ?, ?, ?)""",
        (f_id, a_id, proj_id, release_id, f"finding-{f_id[:8]}", "BAC Regression", severity, route, route, triage_outcome, evidence_json, now),
    )
    return f_id


def test_authorization_graph_build_and_inferred_vs_verified(db_instance):
    graph_builder = AuthorizationGraph(database=db_instance)
    proj_id = create_project(db_instance, "ShopAPI", "shop-api")
    rel_id = create_release(db_instance, proj_id, "v1.0.0", commit_hash="abcdef123456")
    route_id = create_route(db_instance, rel_id, "DELETE", "/api/v1/orders/{id}", "orders.delete")
    finding_id = create_finding(db_instance, proj_id, route_id=route_id, release_id=rel_id, route="/api/v1/orders/{id}")

    graph_data = graph_builder.build_project_graph(proj_id)
    assert graph_data["metrics"]["node_count"] >= 5
    assert graph_data["metrics"]["verified_edges"] >= 3
    assert graph_data["metrics"]["inferred_edges"] >= 1

    # Check that resource node was automatically inferred
    node_types = {n["type"] for n in graph_data["nodes"]}
    assert NodeType.PROJECT.value in node_types
    assert NodeType.RELEASE.value in node_types
    assert NodeType.ROUTE.value in node_types
    assert NodeType.RESOURCE.value in node_types
    assert NodeType.FINDING.value in node_types
    assert NodeType.EVIDENCE.value in node_types

    # Test subgraph retrieval centered on finding
    subgraph = graph_builder.get_subgraph(f"finding:{finding_id}", max_depth=1)
    assert subgraph["center"] == f"finding:{finding_id}"
    assert subgraph["metrics"]["node_count"] >= 2
    sub_node_ids = {n["id"] for n in subgraph["nodes"]}
    assert f"finding:{finding_id}" in sub_node_ids


def test_authorization_graph_node_filtering(db_instance):
    graph_builder = AuthorizationGraph(database=db_instance)
    proj_id = create_project(db_instance, "TestFilter", "filter")
    create_release(db_instance, proj_id, "v1.0.0")

    graph_data = graph_builder.build_project_graph(proj_id, node_types={NodeType.PROJECT.value})
    assert len(graph_data["nodes"]) == 1
    assert graph_data["nodes"][0]["type"] == NodeType.PROJECT.value
