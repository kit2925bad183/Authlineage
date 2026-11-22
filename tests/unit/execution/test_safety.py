"""Unit tests for the host safety and sandbox boundary enforcement."""
from __future__ import annotations

from unittest.mock import patch

import pytest

from authlineage.execution.exceptions import UnsafeTargetError
from authlineage.execution.safety import assert_sandbox_host, validate_redirect_target


class TestSandboxHostSafety:
    def test_loopback_destinations_accepted(self):
        assert_sandbox_host("http://127.0.0.1:5000/api/docs")
        assert_sandbox_host("http://localhost:8080/health")
        assert_sandbox_host("http://[::1]:3000/")

    def test_rfc1918_private_ips_accepted(self):
        # 10.0.0.0/8
        assert_sandbox_host("http://10.0.0.5:8000/api")
        # 172.16.0.0/12
        assert_sandbox_host("http://172.18.0.2:5000/")
        # 192.168.0.0/16
        assert_sandbox_host("http://192.168.1.100:8080/")

    def test_public_ips_rejected(self):
        with pytest.raises(UnsafeTargetError, match="Refusing to probe non-sandbox host"):
            assert_sandbox_host("http://8.8.8.8:53/dns-query")

        with pytest.raises(UnsafeTargetError, match="Refusing to probe non-sandbox host"):
            assert_sandbox_host("http://1.1.1.1/api")

        with pytest.raises(UnsafeTargetError, match="Refusing to probe non-sandbox host"):
            assert_sandbox_host("http://93.184.216.34/index.html")

    def test_cloud_metadata_ip_rejected_immediately(self):
        with pytest.raises(UnsafeTargetError, match="prohibited cloud metadata"):
            assert_sandbox_host("http://169.254.169.254/computeMetadata/v1/")

        with pytest.raises(UnsafeTargetError, match="prohibited cloud metadata"):
            assert_sandbox_host("http://metadata.google.internal/computeMetadata/v1/")

    def test_public_hostname_resolved_and_rejected(self):
        with pytest.raises(UnsafeTargetError):
            assert_sandbox_host("https://example.com/api")

    def test_unresolvable_hostname_fails_closed(self):
        with pytest.raises(UnsafeTargetError, match="Cannot resolve host"):
            assert_sandbox_host("http://this-domain-definitely-does-not-exist-12345.internal:8000/")

    def test_no_hostname_rejected(self):
        with pytest.raises(UnsafeTargetError, match="No hostname in target URL"):
            assert_sandbox_host("file:///etc/passwd")

    def test_extra_allow_override(self):
        # Explicit allowlist override for isolated local testing
        assert_sandbox_host("http://custom-local-container:9000/", extra_allow={"custom-local-container"})

    def test_validate_redirect_target(self):
        # Safe redirect accepted
        assert validate_redirect_target("http://127.0.0.1:5000/login", "http://127.0.0.1:5000/dashboard") == "http://127.0.0.1:5000/dashboard"

        # Redirect to external host rejected
        with pytest.raises(UnsafeTargetError):
            validate_redirect_target("http://127.0.0.1:5000/login", "https://attacker.com/steal-creds")

