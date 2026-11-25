"""Acceptance tests for Phase 13 Security Investigation Timeline."""
import pytest
from authlineage.services.timeline_service import timeline_service


def test_timeline_event_recording_filtering_and_summary():
    proj_id = "proj-timeline-test"

    # 1. Record events of varying types and severities
    evt1 = timeline_service.record_event(
        project_id=proj_id,
        event_type="scan_initiated",
        title="Full Regression Scan Started",
        description="Triggered by CI pipeline",
        severity="INFO",
        actor="ci_runner",
        metadata={"job_id": "job-101"},
    )
    assert evt1["id"].startswith("evt-")
    assert evt1["severity"] == "INFO"

    evt2 = timeline_service.record_event(
        project_id=proj_id,
        event_type="regression_detected",
        title="BAC Regression on /api/v1/payments",
        description="Anonymous access permitted",
        severity="CRITICAL",
        actor="auth_oracle",
        metadata={"finding_uid": "BAC-2026-001"},
    )
    assert evt2["severity"] == "CRITICAL"

    evt3 = timeline_service.record_event(
        project_id=proj_id,
        event_type="policy_evolution_approved",
        title="Intentional Relaxing Approved",
        description="PR #402 signed off by SecOps",
        severity="WARNING",
        actor="sec_lead",
    )

    # 2. Query timeline with filtering
    all_events = timeline_service.list_events(project_id=proj_id)
    assert len(all_events) >= 3

    critical_events = timeline_service.list_events(project_id=proj_id, severity="CRITICAL")
    assert len(critical_events) >= 1
    assert all(e["severity"] == "CRITICAL" for e in critical_events)

    scan_events = timeline_service.list_events(project_id=proj_id, event_type="scan_initiated")
    assert len(scan_events) >= 1
    assert scan_events[0]["event_type"] == "scan_initiated"

    # 3. Timeline summary aggregation
    summary = timeline_service.get_timeline_summary(project_id=proj_id)
    assert summary["total_events"] >= 3
    assert summary["by_severity"]["CRITICAL"] >= 1
    assert "scan_initiated" in summary["by_type"]
    assert "regression_detected" in summary["by_type"]

