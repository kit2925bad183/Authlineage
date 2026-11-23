"""Security verification tests for sandbox hardening (Phase 9 §15)."""
from __future__ import annotations

import pytest
from unittest.mock import patch

from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal
from authlineage.execution.exceptions import (
    DNSRebindingError,
    MaxProbesExceededError,
    PayloadSizeExceededError,
    RedirectSecurityError,
    StateRestorationError,
    UnsafeTargetError,
)
from authlineage.execution.safety import (
    DNSRebindingGuard,
    SecurityConfig,
    assert_sandbox_host,
    check_request_payload_size,
    redact_headers,
    validate_redirect_target,
)
from authlineage.execution.targets import InProcessTarget, SandboxHttpTarget


class TestSecurityHardening:
    def test_01_public_internet_target_rejection(self):
        """Rejects requests directed to public internet addresses."""
        with pytest.raises(UnsafeTargetError, match="Refusing to probe non-sandbox host"):
            assert_sandbox_host("https://google.com/search")

        with pytest.raises(UnsafeTargetError, match="Refusing to probe non-sandbox host"):
            assert_sandbox_host("http://1.1.1.1:8080/metrics")

    def test_02_unauthorized_hostname_rejection(self):
        """Rejects unapproved external domain names fail-closed."""
        with pytest.raises(UnsafeTargetError):
            assert_sandbox_host("http://malicious-external-target.com/api")

    def test_03_unexpected_port_rejection(self):
        """Rejects ports not explicitly approved in sandbox configuration."""
        cfg = SecurityConfig(allowed_ports={5000, 8000})
        # 5000 allowed
        assert_sandbox_host("http://127.0.0.1:5000/health", config=cfg)
        # 9999 prohibited
        with pytest.raises(UnsafeTargetError, match="Prohibited port 9999"):
            assert_sandbox_host("http://127.0.0.1:9999/health", config=cfg)

    def test_04_redirect_to_external_host_rejection(self):
        """Rejects redirects escaping to external hosts."""
        cfg = SecurityConfig(allow_redirects=True, max_redirects=3)
        with pytest.raises(UnsafeTargetError):
            validate_redirect_target(
                "http://127.0.0.1:5000/login",
                "https://attacker.com/steal-token",
                config=cfg,
            )

    def test_05_redirect_scheme_change_rejection(self):
        """Rejects scheme escalation during redirect."""
        cfg = SecurityConfig(allow_redirects=True)
        with pytest.raises(RedirectSecurityError, match="Redirect scheme change"):
            validate_redirect_target(
                "http://127.0.0.1:5000/download",
                "file:///etc/shadow",
                config=cfg,
            )

    def test_06_redirect_count_exceeded_rejection(self):
        """Rejects redirect chains that exceed hop count thresholds."""
        cfg = SecurityConfig(allow_redirects=True, max_redirects=2)
        with pytest.raises(RedirectSecurityError, match="Redirect limit exceeded"):
            validate_redirect_target(
                "http://127.0.0.1:5000/r1",
                "http://127.0.0.1:5000/r3",
                config=cfg,
                hop_count=3,
            )

    def test_07_dns_rebinding_protection(self):
        """Detects DNS rebinding when resolved IP mutates to a public IP."""
        guard = DNSRebindingGuard()
        guard.check_and_pin("internal.local", "127.0.0.1")
        # Mutating to another private IP is tolerated for multi-homed local hosts
        guard.check_and_pin("internal.local", "10.0.0.2")

        # Mutating to public IP triggers DNSRebindingError
        with pytest.raises(DNSRebindingError, match="DNS rebinding detected"):
            guard.check_and_pin("internal.local", "93.184.216.34")

    def test_08_oversized_payload_rejection(self):
        """Rejects request payloads exceeding maximum size threshold."""
        oversized = {"data": "A" * (1_048_576 + 10)}
        with pytest.raises(PayloadSizeExceededError, match="Request payload size"):
            check_request_payload_size(oversized, max_bytes=1_048_576)

    def test_09_maximum_probe_enforcement(self):
        """Enforces configured probe budget ceiling."""
        cfg = SecurityConfig(max_probes=2)
        target = SandboxHttpTarget("http://127.0.0.1:5000", config=cfg)
        target.probe_count = 2
        with pytest.raises(MaxProbesExceededError, match="probe count"):
            target.send("GET", "/health", Principal(label="p"))

    def test_10_credential_redaction(self):
        """Sanitizes authentication headers and sensitive cookies."""
        raw_headers = {
            "Authorization": "Bearer super_secret_token_12345",
            "Cookie": "sessionid=abcde12345; user=admin",
            "X-Api-Key": "key_xyz_live",
            "Content-Type": "application/json",
            "X-Custom-Header": "safe_value",
        }
        redacted = redact_headers(raw_headers)
        assert redacted["Authorization"] == "[REDACTED]"
        assert redacted["Cookie"] == "[REDACTED]"
        assert redacted["X-Api-Key"] == "[REDACTED]"
        assert redacted["Content-Type"] == "application/json"
        assert redacted["X-Custom-Header"] == "safe_value"

