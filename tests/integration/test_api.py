"""Integration tests for AuthLineage REST API endpoints."""
import json
import pytest
from authlineage.api.app import create_app


@pytest.fixture
def client():
    app = create_app({"TESTING": True})
    with app.test_client() as client:
        yield client


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "healthy"
    assert "environment" in data
    assert data["environment"]["database"] == "healthy"


def test_dashboard_summary(client):
    res = client.get("/api/dashboard/summary")
    assert res.status_code == 200
    data = res.get_json()
    assert "metrics" in data
    assert data["metrics"]["total_projects"] >= 1
    assert data["metrics"]["total_routes"] >= 10
    assert "recent_findings" in data


def test_projects_crud(client):
    # List
    res = client.get("/api/projects")
    assert res.status_code == 200
    projects = res.get_json()
    assert len(projects) >= 1

    # Create
    new_proj = {
        "name": "Integration Test Project",
        "framework": "flask",
        "description": "Created during integration testing",
    }
    res = client.post("/api/projects", json=new_proj)
    assert res.status_code == 201
    created = res.get_json()
    proj_id = created["id"]
    assert created["name"] == "Integration Test Project"

    # Get
    res = client.get(f"/api/projects/{proj_id}")
    assert res.status_code == 200

    # Update
    res = client.put(f"/api/projects/{proj_id}", json={"description": "Updated desc"})
    assert res.status_code == 200
    assert res.get_json()["description"] == "Updated desc"

    # Delete
    res = client.delete(f"/api/projects/{proj_id}")
    assert res.status_code == 200

    # Verify 404
    res = client.get(f"/api/projects/{proj_id}")
    assert res.status_code == 404


def test_project_routes_filtering(client):
    res = client.get("/api/projects/proj-doc-bench/routes?method=GET")
    assert res.status_code == 200
    routes = res.get_json()
    assert len(routes) > 0
    assert all(r["method"] == "GET" for r in routes)


def test_run_analysis_workflow(client):
    payload = {
        "project_id": "proj-doc-bench",
        "name": "API Automated Analysis Test",
        "vuln_rel_id": "rel-v100",
        "fixed_rel_id": "rel-v110",
        "later_rel_id": "rel-v120-direct",
        "seed": 99,
    }
    res = client.post("/api/analyses", json=payload)
    assert res.status_code == 201
    data = res.get_json()
    assert data["status"] == "completed"
    assert data["results"]["is_regression"] is True
    assert data["results"]["triage_outcome"] == "REGRESSION"
    assert len(data["findings"]) >= 1


def test_canonical_experiments_and_benchmark(client):
    res = client.get("/api/experiments/results")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ready"
    assert "summary" in data

    # Run quick 2-instance benchmark
    res = client.post("/api/benchmarks/run", json={"n_instances": 2, "seed": 1234})
    assert res.status_code == 201
    bench = res.get_json()
    assert bench["summary"]["n_instances"] == 2
    assert "AL-full" in bench["summary"]["metrics"]


def test_reports_generation(client):
    # JSON project report
    res = client.post("/api/reports/generate", json={"type": "project", "project_id": "proj-doc-bench", "format": "json"})
    assert res.status_code == 200
    assert "findings_summary" in res.get_json()

    # Markdown benchmark report
    res = client.post("/api/reports/generate", json={"type": "benchmark", "format": "markdown"})
    assert res.status_code == 200
    assert b"AuthLineage Controlled Benchmark" in res.data

