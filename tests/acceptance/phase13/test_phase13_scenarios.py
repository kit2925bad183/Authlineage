"""Acceptance tests for Phase 13 Authorization Test Scenario Builder."""
import pytest
from authlineage.services.principal_service import principal_service
from authlineage.services.project_service import project_service
from authlineage.services.scenario_service import scenario_service


@pytest.fixture
def project_with_principals():
    proj = project_service.create_project({
        "name": "Scenario Test App",
        "framework": "FastAPI",
    })
    p_owner = principal_service.create_principal(proj["id"], {
        "name": "Document Owner",
        "role": "resource_owner",
        "tenant_id": "tenant-100",
        "credentials": {"token": "token-owner-100"},
    })
    p_other = principal_service.create_principal(proj["id"], {
        "name": "Other Tenant",
        "role": "other_tenant_user",
        "tenant_id": "tenant-200",
        "credentials": {"token": "token-other-200"},
    })
    return proj, p_owner, p_other


def test_scenario_builder_lifecycle_and_execution(project_with_principals):
    proj, p_owner, p_other = project_with_principals
    pid = proj["id"]

    # 1. Create CRUD scenarios across operations (read, delete, nested, bulk)
    s_read = scenario_service.create_scenario(pid, {
        "name": "Owner Read Document",
        "method": "GET",
        "route": "/api/documents/{id}",
        "principal_id": p_owner["id"],
        "resource_id": "doc-42",
        "operation_type": "read",
        "expected_legitimate_status": 200,
        "expected_unauthorized_status": 403,
    })
    assert s_read["id"].startswith("scen-")
    assert s_read["method"] == "GET"
    assert s_read["operation_type"] == "read"

    s_nested = scenario_service.create_scenario(pid, {
        "name": "Nested User Orders",
        "method": "GET",
        "route": "/api/users/{id}/orders",
        "principal_id": p_other["id"],
        "resource_id": "usr-9",
        "operation_type": "nested",
        "expected_legitimate_status": 200,
        "expected_unauthorized_status": 403,
    })
    assert s_nested["operation_type"] == "nested"

    s_bulk = scenario_service.create_scenario(pid, {
        "name": "Bulk User Export",
        "method": "POST",
        "route": "/api/admin/users/bulk-export",
        "principal_id": p_other["id"],
        "operation_type": "bulk",
        "expected_legitimate_status": 200,
        "expected_unauthorized_status": 403,
    })
    assert s_bulk["operation_type"] == "bulk"

    # 2. List scenarios
    scens = scenario_service.list_scenarios(pid)
    assert len(scens) >= 3

    # 3. Validation on invalid operations
    with pytest.raises(ValueError, match="Invalid operation type"):
        scenario_service.create_scenario(pid, {
            "name": "Bad Scenario",
            "method": "GET",
            "route": "/test",
            "operation_type": "unsupported_op_xyz",
        })

    # 4. Execute single scenario (fallback/simulated mode against offline sandbox)
    run_res = scenario_service.run_scenario(s_read["id"])
    assert run_res["scenario_id"] == s_read["id"]
    assert run_res["outcome"] in ("PASS", "SIMULATED_TARGET_OFFLINE")
    assert run_res["latency_ms"] >= 0

    # 5. Execute all scenarios for project
    all_res = scenario_service.run_all_scenarios(pid)
    assert all_res["total_scenarios"] >= 3
    assert all_res["passed"] + all_res["regressions"] + all_res["failed"] == all_res["total_scenarios"]

    # 6. Cleanup
    assert scenario_service.delete_scenario(s_read["id"]) is True
    assert scenario_service.delete_scenario(s_nested["id"]) is True
    assert scenario_service.delete_scenario(s_bulk["id"]) is True

