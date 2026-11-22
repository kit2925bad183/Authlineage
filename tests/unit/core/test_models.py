"""Unit tests for AuthLineage core data models."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from authlineage.core.enums import AuthKind, ReleaseRole, RouteSource, SandboxStatus
from authlineage.core.exceptions import (
    InvalidPrincipalError,
    InvalidProvenanceError,
    InvalidReleaseError,
    InvalidRouteError,
    InvalidSandboxError,
)
from authlineage.core.models import Principal, Provenance, Release, Route, Sandbox


class TestProvenanceModel:
    def test_valid_provenance(self):
        p = Provenance(
            tool_commit="a1b2c3d",
            app_repo="https://github.com/example/app",
            app_commit="1234567890abcdef1234567890abcdef12345678",
            operator="researcher-1",
        )
        assert p.tool_commit == "a1b2c3d"
        assert p.operator == "researcher-1"
        assert p.created_at.endswith("+00:00")
        assert len(p.sha256()) == 64

    def test_invalid_commit_sha(self):
        with pytest.raises(InvalidProvenanceError):
            Provenance(tool_commit="not-a-hex-sha!")

    def test_invalid_timestamp(self):
        with pytest.raises(InvalidProvenanceError):
            Provenance(created_at="invalid-date-format")

    def test_timezone_aware_required(self):
        # Naive timestamp without timezone
        with pytest.raises(InvalidProvenanceError):
            Provenance(created_at="2026-11-22T10:00:00")


class TestReleaseModel:
    def test_valid_release(self):
        r = Release(
            app="document-service",
            framework="flask",
            version="1.0.0",
            tag="v1.0.0",
            role="vulnerable",
            port=5000,
        )
        assert r.app == "document-service"
        assert r.role == ReleaseRole.VULNERABLE
        assert r.port == 5000
        assert len(r.sha256()) == 64

    def test_invalid_port_range(self):
        with pytest.raises(InvalidReleaseError):
            Release(
                app="doc-svc",
                framework="flask",
                version="1.0",
                tag="v1.0",
                port=70000,  # Exceeds 65535
            )

    def test_invalid_role_rejected(self):
        with pytest.raises(InvalidReleaseError):
            Release(
                app="doc-svc",
                framework="flask",
                version="1.0",
                tag="v1.0",
                role="not_a_valid_role",
            )

    def test_empty_app_name_rejected(self):
        with pytest.raises(InvalidReleaseError):
            Release(
                app="   ",
                framework="flask",
                version="1.0",
                tag="v1.0",
            )


class TestSandboxModel:
    def test_valid_sandbox_defaults(self):
        s = Sandbox(host="127.0.0.1", port=8000)
        assert s.host == "127.0.0.1"
        assert s.no_egress is True
        assert s.status == SandboxStatus.INITIALIZED
        assert s.base_url == "http://127.0.0.1:8000"

    def test_public_host_forbidden(self):
        with pytest.raises(InvalidSandboxError):
            Sandbox(allowed_hosts=["8.8.8.8"])

    def test_cloud_metadata_ip_forbidden(self):
        with pytest.raises(InvalidSandboxError):
            Sandbox(allowed_hosts=["169.254.169.254"])

    def test_empty_allowed_hosts_forbidden(self):
        with pytest.raises(InvalidSandboxError):
            Sandbox(allowed_hosts=[])


class TestRouteModel:
    def test_route_normalization(self):
        r = Route(method="get", path_template="/api/docs/<int:doc_id>/versions")
        assert r.method == "GET"
        assert r.path_template == "/api/docs/{doc_id}/versions"
        assert r.key() == "GET /api/docs/{doc_id}/versions"

    def test_redundant_slashes_normalized(self):
        r = Route(method="post", path_template="//api///v1//export/")
        assert r.path_template == "/api/v1/export"

    def test_invalid_method_rejected(self):
        with pytest.raises(InvalidRouteError):
            Route(method="INVALID_VERB", path_template="/test")

    def test_confidence_boundary_validation(self):
        with pytest.raises(InvalidRouteError):
            Route(method="GET", path_template="/test", confidence=1.5)
        with pytest.raises(InvalidRouteError):
            Route(method="GET", path_template="/test", confidence=-0.1)


class TestPrincipalModel:
    def test_valid_principal(self):
        p = Principal(
            label="attacker_1",
            username="eve",
            secret="canary_secret_12345",
            auth_kind="bearer",
            token="secret_bearer_token_xyz",
        )
        assert p.label == "attacker_1"
        assert p.auth_kind == AuthKind.BEARER
        # Secret values must be masked in string representation
        rep = repr(p)
        assert "canary_secret_12345" not in rep
        assert "secret_bearer_token_xyz" not in rep
        assert "[REDACTED]" in rep

    def test_safe_dict_redaction(self):
        p = Principal(
            label="tenant_user",
            secret="super_secret_pw",
            token="jwt_token_payload",
        )
        safe = p.safe_dict()
        assert safe["secret"] == "[REDACTED_SECRET]"
        assert safe["token"] == "[REDACTED_TOKEN]"

    def test_invalid_auth_kind_rejected(self):
        with pytest.raises(InvalidPrincipalError):
            Principal(label="test", auth_kind="unsupported_auth")

