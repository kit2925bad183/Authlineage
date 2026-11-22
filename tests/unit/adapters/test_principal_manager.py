"""Unit tests for the principal management subsystem."""
from __future__ import annotations

import pytest

from authlineage.adapters.principal_manager import PrincipalManager
from authlineage.core.enums import AuthKind


class TestPrincipalManager:
    @pytest.fixture
    def pm(self) -> PrincipalManager:
        return PrincipalManager(prefix="test_actor")

    def test_anonymous_principal_creation(self, pm: PrincipalManager):
        p = pm.create_principal(label="anonymous")
        assert p.label == "anonymous"
        assert p.auth_kind == AuthKind.NONE
        assert p.secret is None
        assert p.token is None

    def test_basic_auth_principal(self, pm: PrincipalManager):
        p = pm.create_principal(label="owner", auth_kind=AuthKind.BASIC)
        assert p.label == "owner"
        assert p.auth_kind == AuthKind.BASIC
        assert p.username is not None and p.username.startswith("test_actor_owner_")
        assert p.secret is not None and p.secret.startswith("Pw-")
        assert p.token is None

    def test_bearer_token_principal(self, pm: PrincipalManager):
        p = pm.create_principal(label="api_client", auth_kind=AuthKind.BEARER)
        assert p.label == "api_client"
        assert p.auth_kind == AuthKind.BEARER
        assert p.token is not None and p.token.startswith("al_test_jwt_")

    def test_cookie_session_principal(self, pm: PrincipalManager):
        p = pm.create_principal(label="web_user", auth_kind=AuthKind.COOKIE)
        assert p.label == "web_user"
        assert p.auth_kind == AuthKind.COOKIE
        assert p.token is not None and p.token.startswith("al_sess_")
        assert p.secret is not None

    def test_admin_principal_flag(self, pm: PrincipalManager):
        p = pm.create_principal(label="admin", auth_kind=AuthKind.BASIC)
        assert p.extra.get("is_admin") is True

    def test_cross_tenant_principal(self, pm: PrincipalManager):
        p = pm.create_principal(label="cross_tenant", auth_kind=AuthKind.BASIC, tenant_id="tenant-beta")
        assert p.extra.get("tenant_id") == "tenant-beta"

