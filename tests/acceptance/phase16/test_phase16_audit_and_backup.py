"""Phase 16 Acceptance Tests: Audit Logging, Live Hot Backups, and Disaster Recovery Cycle."""
import pytest
import time
from pathlib import Path
from authlineage.security.audit import record_audit
from authlineage.storage.backup import (
    backup_database,
    verify_backup,
    list_backups,
    run_disaster_recovery_cycle,
)
from authlineage.storage.db import db


def test_audit_logging_and_querying():
    ws_id = f"ws-audit-{int(time.time()*1000)}"
    op_email = "auditor@enterprise.io"

    # Record security audit event
    audit_id = record_audit(
        operator=op_email,
        action="TEST_SECURITY_ACTION",
        resource_type="policy",
        resource_id="pol-12345",
        details={"status": "revoked", "workspace_id": ws_id},
    )
    assert audit_id > 0

    # Query audit record from DB
    row = db.fetchone("SELECT * FROM audit_logs WHERE id = ?;", (audit_id,))
    assert row is not None
    assert row["operator"] == op_email
    assert row["action"] == "TEST_SECURITY_ACTION"
    assert "pol-12345" in row["resource_id"]


def test_hot_backup_and_integrity_verification():
    # Trigger hot backup
    target_backup = backup_database()
    assert Path(target_backup).exists()

    # Verify backup integrity
    verification = verify_backup(target_backup)
    assert verification["valid"] is True
    assert verification["integrity_check"] == "ok"
    assert verification["meta_checksum_match"] is True
    assert verification["tables_count"] >= 30

    # Ensure listed in backups utility
    backups = list_backups()
    assert any(b["filename"] == target_backup.name for b in backups)


def test_disaster_recovery_end_to_end_cycle():
    dr_result = run_disaster_recovery_cycle()
    assert dr_result["success"] is True
    assert dr_result["tables_count"] >= 30
    assert dr_result["verification"]["valid"] is True
    assert dr_result["sha256"] is not None
