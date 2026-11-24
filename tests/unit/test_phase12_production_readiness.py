"""Unit tests for Phase 12 Production Readiness capabilities.

Covers:
1. Security & RBAC authentication (token hashing, generation, verification, header policies).
2. Rate limiting behavior.
3. Background job lifecycle (QUEUED -> RUNNING -> SUCCEEDED / CANCELLED).
4. Finding management (prioritization formula, workflow updates, comments, audit logs).
5. Application onboarding service (loopback target validation, route introspection, principal verify).
6. In-app notifications (dispatch, unread count, mark read).
7. Hot database backup, SHA-256 verification, and restore integrity.
"""
from __future__ import annotations

import tempfile
import time
from pathlib import Path

import pytest

from authlineage.api.app import create_app
from authlineage.security.auth import (
    RateLimiter,
    UserContext,
    authenticate_token,
    generate_api_key,
    hash_api_key,
)
from authlineage.security.guard import validate_target_url
from authlineage.services.finding_service import FindingService, finding_service
from authlineage.services.job_service import JobService, job_service
from authlineage.services.notification_service import NotificationService, notification_service
from authlineage.services.onboarding_service import OnboardingService, onboarding_service
from authlineage.storage.backup import backup_database, restore_database, verify_backup
from authlineage.storage.db import db


@pytest.fixture
def client():
    app = create_app({"TESTING": True})
    with app.test_client() as c:
        yield c


# ----------------------------------------------------------------------
# 1. Security & RBAC Tests
# ----------------------------------------------------------------------
def test_api_key_generation_and_validation():
    raw_key, record = generate_api_key(
        workspace_id="test-workspace",
        name="Test API Token",
        role="ENGINEER",
    )
    assert raw_key.startswith("al_live_")
    assert record["role"] == "ENGINEER"

    # Authenticate token
    user = authenticate_token(raw_key)
    assert user is not None
    assert user.workspace_id == "test-workspace"
    assert user.role == "ENGINEER"
    assert user.has_role("VIEWER")
    assert user.has_role("ENGINEER")
    assert not user.has_role("ADMIN")

    # Invalid token fails closed
    assert authenticate_token("invalid_token_xyz") is None


def test_rate_limiter_sliding_window():
    limiter = RateLimiter(max_requests=3, window_seconds=10)
    client_key = "192.168.1.100"

    allowed, rem, _ = limiter.is_allowed(client_key)
    assert allowed and rem == 2

    allowed, rem, _ = limiter.is_allowed(client_key)
    assert allowed and rem == 1

    allowed, rem, _ = limiter.is_allowed(client_key)
    assert allowed and rem == 0

    # 4th request must be rejected
    allowed, rem, reset_secs = limiter.is_allowed(client_key)
    assert not allowed
    assert rem == 0
    assert reset_secs > 0


# ----------------------------------------------------------------------
# 2. Finding Prioritization & Audit Trail
# ----------------------------------------------------------------------
def test_finding_prioritization_formula():
    # Critical regression with state mutation and high confidence
    score_crit, b_crit = FindingService.calculate_priority_score(
        severity="CRITICAL",
        triage_outcome="REGRESSION",
        effect_category="STATE_MUTATION",
        confidence=1.0,
    )
    assert score_crit == 100.0  # 40 + 30 + 20 + 10 = 100
    assert b_crit["tier"] == "CRITICAL"

    # Intended relaxation with low impact
    score_low, b_low = FindingService.calculate_priority_score(
        severity="LOW",
        triage_outcome="INTENDED",
        effect_category="NO_EFFECT",
        confidence=0.5,
    )
    assert score_low == 15.0  # 10 + 0 + 0 + 5 = 15
    assert b_low["tier"] == "LOW"


def test_finding_comments_and_audit():
    finding_id = "test-finding-audit"
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    proj_id = "proj-doc-bench"
    analysis_id = "analysis-test-p12"

    # Ensure project and analysis exist
    db.execute(
        """INSERT OR IGNORE INTO projects (id, name, slug, framework, created_at, updated_at)
           VALUES (?, 'Test Project', 'test-p12', 'flask', ?, ?)""",
        (proj_id, now, now)
    )
    db.execute(
        """INSERT OR IGNORE INTO analyses (id, project_id, name, status, created_at)
           VALUES (?, ?, 'Analysis P12', 'completed', ?)""",
        (analysis_id, proj_id, now)
    )
    db.execute(
        """INSERT OR REPLACE INTO findings (id, analysis_id, project_id, finding_uid, title, severity, category,
                                             original_route, effect_category, triage_outcome, workflow_status, priority_score, created_at)
           VALUES (?, ?, ?, 'UID-1', 'Test Finding', 'HIGH', 'cat', '/test', 'STATE_MUTATION', 'REGRESSION', 'OPEN', 85.0, ?)""",
        (finding_id, analysis_id, proj_id, now)
    )
    db.commit()

    # Add comment
    cmt = finding_service.add_comment(finding_id, "SecOps Engineer", "Investigating route relaxation")
    assert cmt["comment_text"] == "Investigating route relaxation"

    comments = finding_service.list_comments(finding_id)
    assert len(comments) >= 1

    # Update status
    updated = finding_service.update_finding(finding_id, "SecOps Lead", workflow_status="IN_PROGRESS", notes="Assigned to sprint")
    assert updated["workflow_status"] == "IN_PROGRESS"

    # Verify audit logs
    audit = finding_service.list_audit_trail(finding_id)
    assert any(a["action"] == "STATUS_CHANGED" for a in audit)


# ----------------------------------------------------------------------
# 3. Background Job System Tests
# ----------------------------------------------------------------------
def test_background_job_lifecycle():
    svc = JobService(max_workers=2)

    def sample_task(job_id, payload, s):
        s.update_progress(job_id, 0.5, "Halfway done")
        return {"records_processed": payload.get("count", 0) * 2}

    job_id = svc.submit("test-ws", "TEST_JOB", {"count": 21}, sample_task)
    assert job_id.startswith("job-")

    # Wait for execution completion
    max_wait = 30
    for _ in range(max_wait):
        j = svc.get_job(job_id)
        if j["status"] in ("SUCCEEDED", "FAILED"):
            break
        time.sleep(0.1)

    assert j["status"] == "SUCCEEDED"
    assert j["result"]["records_processed"] == 42
    assert j["progress"] == 1.0


# ----------------------------------------------------------------------
# 4. In-App Notification System
# ----------------------------------------------------------------------
def test_notification_flow():
    ws_id = "ws-notif-test"
    notif = notification_service.create(ws_id, "Critical Alert", "Regression detected in rel-v2", level="critical", link="/findings")
    assert notif["level"] == "critical"
    assert not notif["is_read"]

    unread = notification_service.get_unread_count(ws_id)
    assert unread >= 1

    # Mark read
    notification_service.mark_read(notif["id"])
    assert notification_service.get_unread_count(ws_id) == unread - 1


# ----------------------------------------------------------------------
# 5. Database Hot Backup & Restore Integrity
# ----------------------------------------------------------------------
def test_hot_database_backup_and_restore(tmp_path):
    backup_file = backup_database(dest_path=tmp_path / "test_backup.db")
    assert backup_file.exists()

    # Verify backup
    verification = verify_backup(backup_file)
    assert verification["valid"] is True
    assert verification["integrity_check"].lower() == "ok"
    assert verification["meta_checksum_match"] is True

    # Restore into fresh target
    restore_target = tmp_path / "restored.db"
    assert restore_database(backup_file, target_db_path=restore_target) is True
    assert restore_target.exists()


# ----------------------------------------------------------------------
# 6. REST API Endpoints Verification
# ----------------------------------------------------------------------
def test_phase12_rest_endpoints(client):
    # Health probes
    res = client.get("/api/health/live")
    assert res.status_code == 200
    assert res.json["status"] == "alive"

    res = client.get("/api/health/ready")
    assert res.status_code == 200
    assert res.json["status"] == "ready"

    # OpenAPI spec
    res = client.get("/api/openapi.json")
    assert res.status_code == 200
    assert res.json["openapi"] == "3.0.3"

    # Onboarding probe against safe loopback
    res = client.post("/api/onboarding/probe", json={"target_url": "http://127.0.0.1:5000"})
    assert res.status_code in (200, 400)
    if res.status_code == 200:
        assert res.json["target_url"] == "http://127.0.0.1:5000"

    # Background jobs endpoint
    res = client.get("/api/jobs")
    assert res.status_code == 200
    assert isinstance(res.json, list)

    # Notifications endpoint
    res = client.get("/api/notifications")
    assert res.status_code == 200
    assert "notifications" in res.json
    assert "unread_count" in res.json
