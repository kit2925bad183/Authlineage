"""Acceptance tests for Phase 6: Triage API endpoints, SQLite storage, and schema migrations."""

import pytest
import sqlite3
import json

from authlineage.api.app import create_app
from authlineage.storage.triage_store import TriageStore, apply_migration_phase6, rollback_migration_phase6
from authlineage.triage.models import (
    TriageInput,
    EvidenceItem,
)
from authlineage.triage.triage import triage_policy_change


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_triage_evaluate_api_success(client):
    payload = {
        "mapping_outcome": "MATCHED",
        "relaxed": True,
        "legit_control_ok": True,
        "observation_stable": True,
        "project_id": "proj_acceptance_1",
        "release_id": "rel_v2",
        "route": "/api/v1/metrics",
        "operation": "read",
        "mode": "default",
        "evidence_items": [
            {
                "evidence_id": "test_ev_1",
                "evidence_type": "test_asserts_new_access",
                "source_file": "tests/test_metrics.py",
                "description": "Integration test validating public metrics",
                "verified": True,
            },
            {
                "evidence_id": "doc_ev_1",
                "evidence_type": "release_note",
                "source_file": "docs/RELEASE_NOTES.md",
                "description": "Public metrics documented in release notes",
                "verified": True,
            },
        ],
    }

    response = client.post("/api/v1/triage/evaluate", json=payload)
    assert response.status_code == 201
    data = response.get_json()
    assert data["outcome"] == "INTENDED"
    assert data["rule_id"] == "R4_corroborated_intent"
    assert "triage_id" in data
    assert "input_fingerprint" in data
    assert "result_fingerprint" in data

    triage_id = data["triage_id"]

    # Verify GET by ID
    get_res = client.get(f"/api/v1/triage/{triage_id}")
    assert get_res.status_code == 200
    run_data = get_res.get_json()
    assert run_data["outcome"] == "INTENDED"
    assert run_data["project_id"] == "proj_acceptance_1"

    # Verify GET evidence by ID
    ev_res = client.get(f"/api/v1/triage/{triage_id}/evidence")
    assert ev_res.status_code == 200
    ev_data = ev_res.get_json()
    assert len(ev_data["evidence"]) == 2

    # Verify GET explanation by ID
    exp_res = client.get(f"/api/v1/triage/{triage_id}/explanation")
    assert exp_res.status_code == 200
    exp_data = exp_res.get_json()
    assert exp_data["outcome"] == "INTENDED"
    assert "human_explanation" in exp_data


def test_triage_evaluate_api_invalid_input(client):
    # Invalid mode should trigger 400 validation error
    bad_payload = {
        "mapping_outcome": "MATCHED",
        "relaxed": True,
        "mode": "non_existent_mode",
    }
    response = client.post("/api/v1/triage/evaluate", json=bad_payload)
    assert response.status_code == 400
    err = response.get_json()
    assert "error" in err


def test_triage_runs_and_findings_endpoints(client):
    # Query runs
    runs_res = client.get("/api/v1/triage/runs")
    assert runs_res.status_code == 200
    data = runs_res.get_json()
    assert "runs" in data
    assert "count" in data

    # Query findings
    findings_res = client.get("/api/v1/triage/findings")
    assert findings_res.status_code == 200
    assert isinstance(findings_res.get_json(), list)


def test_triage_reevaluate_api(client):
    # 1. Create a run in lenient mode with no evidence (unexplained relaxation)
    payload = {
        "mapping_outcome": "MATCHED",
        "relaxed": True,
        "legit_control_ok": True,
        "observation_stable": True,
        "project_id": "proj_reeval",
        "route": "/api/v1/config",
        "mode": "lenient",
        "evidence_items": [],
    }

    eval_res = client.post("/api/v1/triage/evaluate", json=payload)
    assert eval_res.status_code == 201
    data = eval_res.get_json()
    assert data["outcome"] == "REGRESSION"  # In lenient mode, unexplained relaxation presumes REGRESSION
    triage_id = data["triage_id"]

    # 2. Re-evaluate with default mode
    reeval_payload = {
        "mode": "default",
    }
    reeval_res = client.post(f"/api/v1/triage/{triage_id}/re-evaluate", json=reeval_payload)
    assert reeval_res.status_code == 200
    reeval_data = reeval_res.get_json()
    # In default mode without evidence, it must be UNCERTAIN
    assert reeval_data["outcome"] == "UNCERTAIN"
    assert reeval_data["triage_id"] != triage_id  # Historical run preserved, new ID issued
    assert reeval_data["previous_triage_id"] == triage_id

    # Old run still exists and remains unchanged
    old_run = client.get(f"/api/v1/triage/{triage_id}").get_json()
    assert old_run["outcome"] == "REGRESSION"


def test_triage_store_database_operations():
    store = TriageStore()

    t_input = TriageInput(
        mapping_outcome="MATCHED",
        relaxed=True,
        legit_control_ok=True,
        observation_stable=True,
        mode="default",
        evidence_items=[
            EvidenceItem(
                evidence_id="ev_anti_db",
                evidence_type="fix_hunk_removed",
                source_commit="commit_123",
                description="Fix hunk was removed in refactoring",
                verified=True,
            )
        ],
    )

    result = triage_policy_change(t_input)
    assert result.outcome == "REGRESSION"

    # Save to store
    triage_id = store.save_triage_run(
        result=result,
        project_id="proj_db_store_test",
        release_id="rel_db_test",
        route="/api/admin/users",
        operation="read",
        evidence_items=t_input.evidence_items,
    )
    assert triage_id.startswith("trg-")

    # Retrieve run
    run = store.get_triage_run(triage_id)
    assert run is not None
    assert run["outcome"] == "REGRESSION"
    assert run["project_id"] == "proj_db_store_test"
    assert run["rule_id"] == "R3_anti_intent"

    # Retrieve evidence
    evidence = store.get_triage_evidence(triage_id)
    assert len(evidence) == 1
    assert evidence[0]["evidence_type"] == "fix_hunk_removed"
    assert evidence[0]["polarity"] == "anti_intent"

    # Query by project
    runs = store.list_triage_runs(project_id="proj_db_store_test")
    assert len(runs) >= 1

    # Query by outcome
    reg_runs = store.list_triage_runs(outcome="REGRESSION")
    assert len(reg_runs) >= 1


def test_triage_migration_and_rollback():
    # Test apply and rollback
    rollback_migration_phase6()
    # Check that tables are dropped
    from authlineage.storage.db import db
    rows = db.fetchall(
        "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('triage_runs', 'triage_evidence');"
    )
    assert len(rows) == 0

    # Re-apply
    apply_migration_phase6()
    rows = db.fetchall(
        "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('triage_runs', 'triage_evidence');"
    )
    assert len(rows) == 2
