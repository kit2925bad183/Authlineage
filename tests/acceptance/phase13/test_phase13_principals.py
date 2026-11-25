"""Acceptance tests for Phase 13 Principal and Permission Management."""
import pytest
from authlineage.services.principal_service import principal_service
from authlineage.services.project_service import project_service
from authlineage.storage.db import db


@pytest.fixture
def test_project():
    proj = project_service.create_project({
        "name": "Phase13 Auth App",
        "framework": "Flask",
        "description": "App for Phase 13 acceptance testing",
    })
    yield proj


def test_principal_lifecycle_and_secret_masking(test_project):
    pid = test_project["id"]

    # 1. Create principal with secret token
    raw_token = "secret_super_secure_bearer_token_12345"
    created = principal_service.create_principal(pid, {
        "name": "Acme Admin User",
        "role": "admin",
        "tenant_id": "tenant-corp-a",
        "permissions": ["admin:all", "read:reports"],
        "credentials": {"token": raw_token, "api_key": "raw_secret_key_999"},
    })

    assert created["id"].startswith("princ-")
    assert created["name"] == "Acme Admin User"
    assert created["role"] == "admin"
    assert created["tenant_id"] == "tenant-corp-a"
    assert "admin:all" in created["permissions"]
    
    # Verify strict secret masking: raw secret must NOT be in default credentials dictionary
    assert raw_token not in str(created["credentials"])
    assert "raw_secret_key_999" not in str(created["credentials"])
    assert "[MASKED_HMAC_" in created["credentials"]["token"]

    # 2. List principals
    princ_list = principal_service.list_principals(pid)
    assert len(princ_list) >= 1
    found = next(p for p in princ_list if p["id"] == created["id"])
    assert raw_token not in str(found["credentials"])

    # 3. Retrieve with unmasked secrets for execution engine
    internal_princ = principal_service.get_principal(created["id"], include_secrets=True)
    assert internal_princ["credentials"]["token"] == raw_token

    # 4. Validation probe
    val = principal_service.validate_principal(created["id"])
    assert val["status"] == "VALID"
    assert val["has_tenant_isolation"] is True
    assert val["permission_count"] == 2
    assert "Authorization" in val["headers_preview"]
    assert raw_token not in str(val["headers_preview"])

    # 5. Role constraint validation
    with pytest.raises(ValueError, match="Invalid principal role"):
        principal_service.create_principal(pid, {
            "name": "Hacker",
            "role": "super_unauthorized_role_xyz",
        })

    # 6. Anonymous principal verification
    anon = principal_service.create_principal(pid, {
        "name": "Anonymous Visitor",
        "role": "anonymous",
    })
    assert anon["role"] == "anonymous"
    anon_val = principal_service.validate_principal(anon["id"])
    assert anon_val["status"] == "VALID"

    # 7. Cleanup
    assert principal_service.delete_principal(created["id"]) is True
    assert principal_service.delete_principal(anon["id"]) is True

