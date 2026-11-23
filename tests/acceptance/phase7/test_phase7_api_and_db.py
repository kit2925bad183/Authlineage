"""Acceptance tests for Phase 7 REST APIs, SQLite storage, and migrations."""
import json
import pytest

from authlineage.api.app import create_app
from authlineage.storage.phase7_store import (
    apply_migration_phase7,
    rollback_migration_phase7,
)
from authlineage.storage.store import ContentAddressedStore


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_localization_evaluate_api(client):
    payload = {
        "project_id": "proj_acc_loc",
        "ordered_release_ids": ["R1", "R2", "R3", "R4", "R5"],
        "reference_vulnerable_id": "R1",
        "reference_fixed_id": "R2",
        "candidate_operation": "read",
        "route": "/api/v1/docs",
        "method": "GET",
        "observations": {
            "R1": {"observation_id": "o1", "release_id": "R1", "state": "ALLOWED"},
            "R2": {"observation_id": "o2", "release_id": "R2", "state": "DENIED"},
            "R3": {"observation_id": "o3", "release_id": "R3", "state": "DENIED"},
            "R4": {"observation_id": "o4", "release_id": "R4", "state": "ALLOWED"},
            "R5": {"observation_id": "o5", "release_id": "R5", "state": "ALLOWED"},
        },
    }

    res = client.post("/api/v1/localization/evaluate", json=payload)
    assert res.status_code == 201
    data = res.get_json()
    assert data["outcome"] == "LOCALIZED"
    assert data["first_affected_release"] == "R4"
    assert "localization_id" in data
    loc_id = data["localization_id"]

    # Verify detail
    det_res = client.get(f"/api/v1/localization/{loc_id}")
    assert det_res.status_code == 200
    det_data = det_res.get_json()
    assert det_data["outcome"] == "LOCALIZED"
    assert len(det_data["observations"]) == 5

    # Verify list
    list_res = client.get("/api/v1/localization/runs?project_id=proj_acc_loc")
    assert list_res.status_code == 200
    runs = list_res.get_json()["runs"]
    assert len(runs) >= 1

    # Verify export
    exp_res = client.get(f"/api/v1/localization/{loc_id}/export")
    assert exp_res.status_code == 200
    assert exp_res.headers["Content-Type"] == "application/json"


def test_localization_api_invalid_input(client):
    bad_payload = {
        "project_id": "proj_bad",
        "ordered_release_ids": ["R1"],  # Less than 2 releases
    }
    res = client.post("/api/v1/localization/evaluate", json=bad_payload)
    assert res.status_code == 400


def test_benchmark_api_lifecycle(client):
    # 1. Create dataset
    create_res = client.post(
        "/api/v1/benchmark/datasets",
        json={"master_seed": 77, "n_instances": 1},
    )
    assert create_res.status_code == 201
    ds_data = create_res.get_json()
    assert ds_data["total_cases"] == 7
    ds_id = ds_data["dataset_id"]

    # 2. List datasets
    ds_list = client.get("/api/v1/benchmark/datasets").get_json()
    assert ds_list["count"] >= 1

    # 3. List cases
    cases_res = client.get(f"/api/v1/benchmark/cases?dataset_id={ds_id}")
    assert cases_res.status_code == 200
    cases_data = cases_res.get_json()
    assert cases_data["count"] == 7

    # 4. Get manifest
    manifest_res = client.get("/api/v1/benchmark/manifest")
    assert manifest_res.status_code == 200
    assert "manifest_hash" in manifest_res.get_json()

    # 5. Run evaluation method
    run_res = client.post(
        "/api/v1/benchmark/run-method",
        json={"method_id": "authlineage_full", "dataset_id": ds_id, "n_instances": 1},
    )
    assert run_res.status_code == 200
    run_data = run_res.get_json()
    assert run_data["method_id"] == "authlineage_full"
    assert run_data["summary"]["cases_evaluated"] == 7

    # 6. List benchmark runs
    runs_res = client.get(f"/api/v1/benchmark/runs?dataset_id={ds_id}")
    assert runs_res.status_code == 200
    assert runs_res.get_json()["count"] >= 1


def test_storage_api(client):
    # Put a test record in content store
    store = ContentAddressedStore()
    h = store.put({"api_test": "val"}, record_type="api_test")

    # Verify endpoint
    v_res = client.get(f"/api/v1/storage/verify/{h}")
    assert v_res.status_code == 200
    assert v_res.get_json()["verified"] is True

    # Record detail endpoint
    rec_res = client.get(f"/api/v1/storage/record/{h}")
    assert rec_res.status_code == 200
    assert rec_res.get_json()["content_hash"] == h

    # Export record
    exp_res = client.get(f"/api/v1/storage/export/{h}")
    assert exp_res.status_code == 200

    # Export bundle
    bundle_res = client.post("/api/v1/storage/export-bundle", json={"hashes": [h]})
    assert bundle_res.status_code == 200
    assert bundle_res.get_json()["record_count"] == 1


def test_phase7_migrations():
    from authlineage.storage.db import db
    # Rollback
    rollback_migration_phase7()
    rows = db.fetchall(
        "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('localization_runs', 'benchmark_cases');"
    )
    assert len(rows) == 0

    # Re-apply
    apply_migration_phase7()
    rows = db.fetchall(
        "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('localization_runs', 'benchmark_cases');"
    )
    assert len(rows) == 2

