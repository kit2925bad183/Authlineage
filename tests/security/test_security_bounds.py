"""Security boundary and isolation tests for AuthLineage."""
import pytest
from authlineage.execution.executor import assert_sandbox_host, UnsafeTargetError
from authlineage.security.guard import mask_sensitive_data, sanitize_evidence_dict
from authlineage.storage.db import db


def test_host_guard_refuses_public_destinations():
    public_targets = [
        "https://example.com/api",
        "http://8.8.8.8/test",
        "https://google.com",
        "http://1.1.1.1:8080/v1/resource",
        "http://github.com/login",
    ]
    for target in public_targets:
        with pytest.raises(UnsafeTargetError):
            assert_sandbox_host(target)


def test_host_guard_allows_private_and_loopback():
    allowed_targets = [
        "http://127.0.0.1:5000/api/docs",
        "http://localhost:8000/health",
        "http://10.0.0.5:9000/test",
        "http://192.168.1.100:8080/probe",
        "http://172.20.0.2:5000/api",
    ]
    for target in allowed_targets:
        # Should not raise
        assert_sandbox_host(target)


def test_token_and_secret_masking():
    raw_text = "Authorization: Bearer secret_token_xyz_1234567890\nCookie: sessionid=abcdef1234567890\npassword: 'super_secret_pass'"
    masked = mask_sensitive_data(raw_text)
    assert "secret_token_xyz_1234567890" not in masked
    assert "[REDACTED_BEARER_TOKEN]" in masked
    assert "abcdef1234567890" not in masked
    assert "[REDACTED_SESSION_ID]" in masked


def test_sanitize_evidence_dict():
    ev = {
        "canary": "cnry_1234567890",
        "auth_token": "Bearer test123456789",
        "session_cookie": "sessionid=xyz987654321",
        "nested": {
            "password": "plain_password_123",
            "safe_field": 42,
        },
    }
    sanitized = sanitize_evidence_dict(ev)
    assert sanitized["auth_token"] == "[REDACTED_SENSITIVE_FIELD]"
    assert sanitized["session_cookie"] == "[REDACTED_SENSITIVE_FIELD]"
    assert sanitized["nested"]["safe_field"] == 42


def test_database_parameterization_safety():
    # Attempt SQL injection string
    injection_param = "' OR 1=1 --"
    res = db.fetchall("SELECT * FROM projects WHERE name = ?;", (injection_param,))
    # Must safely return empty list without executing injection
    assert res == []

