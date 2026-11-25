"""Acceptance tests for Phase 13 Continuous Authorization Monitoring."""
import pytest
from authlineage.services.monitoring_service import monitoring_service
from authlineage.services.project_service import project_service


@pytest.fixture
def project_with_two_releases():
    proj = project_service.create_project({
        "name": "Continuous Monitor App",
        "framework": "Django",
    })
    r1 = project_service.create_release(proj["id"], {
        "version": "1.0.0",
        "tag": "v1.0.0",
        "role": "baseline",
    })
    r2 = project_service.create_release(proj["id"], {
        "version": "1.1.0",
        "tag": "v1.1.0",
        "role": "candidate",
    })
    return proj, r1, r2


def test_monitor_lifecycle_and_triggers(project_with_two_releases):
    proj, r1, r2 = project_with_two_releases
    pid = proj["id"]

    # 1. Create continuous monitor
    mon = monitoring_service.create_monitor(pid, {
        "name": "Nightly Regression Watcher",
        "trigger_type": "webhook",
        "comparison_strategy": "parent_release",
        "retry_count": 3,
        "timeout_seconds": 45,
        "webhook_secret": "ci-secret-token-1234",
    })

    assert mon["id"].startswith("mon-")
    assert mon["name"] == "Nightly Regression Watcher"
    assert mon["trigger_type"] == "webhook"
    assert mon["has_secret"] is True
    assert mon["retry_count"] == 3
    assert mon["timeout_seconds"] == 45

    # 2. List monitors
    mon_list = monitoring_service.list_monitors(pid)
    assert len(mon_list) >= 1
    assert any(m["id"] == mon["id"] for m in mon_list)

    # 3. Trigger monitor execution
    trig_res = monitoring_service.trigger_monitor(mon["id"])
    assert trig_res["status"] in ("QUEUED", "DEDUPLICATED")
    if trig_res["status"] == "QUEUED":
        assert "job_id" in trig_res
        assert trig_res["base_release"] == "1.0.0"
        assert trig_res["target_release"] == "1.1.0"

    # 4. CI Webhook ingestion
    webhook_payload = {
        "ref": "refs/heads/main",
        "after": "deadbeef12345678",
        "repository": {"name": "monitored-repo"},
    }
    wh_res = monitoring_service.handle_ci_webhook(pid, webhook_payload)
    assert wh_res["status"] == "PROCESSED"
    assert wh_res["monitor_id"] == mon["id"]

    # 5. Update monitor
    updated = monitoring_service.update_monitor(mon["id"], {
        "name": "Updated Watcher",
        "trigger_type": "schedule",
        "comparison_strategy": "latest_stable",
        "schedule_cron": "0 2 * * *",
    })
    assert updated["name"] == "Updated Watcher"
    assert updated["trigger_type"] == "schedule"
    assert updated["schedule_cron"] == "0 2 * * *"

    # 6. Delete monitor
    assert monitoring_service.delete_monitor(mon["id"]) is True

