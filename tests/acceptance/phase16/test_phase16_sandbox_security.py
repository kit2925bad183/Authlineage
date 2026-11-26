"""Phase 16 Acceptance Tests: Sandbox Security, SSRF Prevention & Metadata Protection."""
import pytest
from authlineage.execution.executor import assert_sandbox_host, UnsafeTargetError
from authlineage.execution.safety import (
    validate_redirect_target,
    check_request_payload_size,
    RedirectSecurityError,
    PayloadSizeExceededError,
    SecurityConfig,
)


def test_reject_cloud_metadata_endpoints():
    metadata_targets = [
        "http://169.254.169.254/latest/meta-data/",
        "http://169.254.170.2/v2/credentials",
        "http://metadata.google.internal/computeMetadata/v1/",
        "http://100.100.100.200/latest/meta-data/",
        "http://instance-data/latest/meta-data/",
    ]
    for target in metadata_targets:
        with pytest.raises(UnsafeTargetError):
            assert_sandbox_host(target)


def test_reject_zero_ip_and_public_destinations():
    unsafe_targets = [
        "http://0.0.0.0:8000/api",
        "http://8.8.8.8/test",
        "https://api.github.com/repos",
        "http://1.1.1.1:5000",
    ]
    for target in unsafe_targets:
        with pytest.raises(UnsafeTargetError):
            assert_sandbox_host(target)


def test_allow_loopback_and_private_sandbox_targets():
    safe_targets = [
        "http://127.0.0.1:5000/api/health",
        "http://localhost:8000/v1/routes",
        "http://10.0.0.2:8080/probe",
        "http://192.168.1.50:5000/status",
        "http://172.18.0.4:8000/test",
    ]
    for target in safe_targets:
        assert_sandbox_host(target)


def test_redirect_security_boundary_enforcement():
    config_no_redirects = SecurityConfig(allow_redirects=False)

    # Disallowed redirect policy
    with pytest.raises(RedirectSecurityError):
        validate_redirect_target(
            "http://localhost:5000/old",
            "http://localhost:5000/new",
            config=config_no_redirects,
        )

    # Allowed redirect within sandbox
    config_allowed = SecurityConfig(allow_redirects=True, max_redirects=3)
    res = validate_redirect_target(
        "http://127.0.0.1:5000/v1/resource",
        "http://127.0.0.1:5000/v2/resource",
        config=config_allowed,
    )
    assert res == "http://127.0.0.1:5000/v2/resource"

    # Prohibit redirect to external destination
    with pytest.raises(UnsafeTargetError):
        validate_redirect_target(
            "http://127.0.0.1:5000/redirect",
            "https://evil-attacker.com/steal",
            config=config_allowed,
        )


def test_request_payload_size_enforcement():
    # 500 bytes under 1000 byte limit -> ok
    check_request_payload_size("A" * 500, max_bytes=1000)

    # 1500 bytes over 1000 byte limit -> raise PayloadSizeExceededError
    with pytest.raises(PayloadSizeExceededError):
        check_request_payload_size("A" * 1500, max_bytes=1000)
