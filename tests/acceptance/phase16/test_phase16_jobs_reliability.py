"""Phase 16 Acceptance Tests: Background Job Reliability, Retries, Timeouts, and Idempotency."""
import pytest
import time
from authlineage.services.job_service import job_service
from authlineage.storage.db import db, _utcnow


def test_job_lifecycle_and_progress_tracking():
    ws_id = f"ws-jobs-{int(time.time()*1000)}"
    executed = False

    def sample_task(job_id, payload, svc):
        nonlocal executed
        svc.update_progress(job_id, 0.5, "Halfway done")
        time.sleep(0.05)
        executed = True
        return {"result_data": 42}

    job_id = job_service.submit(
        workspace_id=ws_id,
        job_type="TEST_ANALYSIS",
        payload={"param": "value"},
        task_fn=sample_task,
    )

    # Wait for completion
    for _ in range(30):
        rec = job_service.get_job(job_id)
        if rec and rec["status"] in ("SUCCEEDED", "FAILED"):
            break
        time.sleep(0.05)

    assert executed is True
    rec = job_service.get_job(job_id)
    assert rec["status"] == "SUCCEEDED"
    assert rec["progress"] == 1.0
    assert rec["result"]["result_data"] == 42


def test_duplicate_job_prevention_idempotency():
    ws_id = f"ws-idemp-{int(time.time()*1000)}"
    job_type = "REPEATED_TASK"
    payload = {"dataset": "cases_v1"}

    job_id_1 = job_service.create_job(ws_id, job_type, payload)
    # Creating with same workspace, job_type, and payload while first is active returns the same ID
    job_id_2 = job_service.create_job(ws_id, job_type, payload)

    assert job_id_1 == job_id_2


def test_stale_job_timeout_reaping():
    ws_id = f"ws-timeout-{int(time.time()*1000)}"
    job_id = job_service.create_job(ws_id, "STALLED_JOB", {"data": 1}, timeout_seconds=1)

    # Artificially set status to RUNNING with old heartbeat
    old_time = "2026-01-01T00:00:00+00:00"
    db.execute(
        "UPDATE jobs SET status = 'RUNNING', heartbeat_at = ?, updated_at = ? WHERE id = ?;",
        (old_time, old_time, job_id),
    )
    db.commit()

    reaped_count = job_service.reap_stale_jobs()
    assert reaped_count >= 1

    job_rec = job_service.get_job(job_id)
    assert job_rec["status"] == "TIMEOUT"
    assert "timed out after inactivity" in job_rec["message"]
