"""Principal management and test identity synthesis subsystem.

Provides deterministic synthesis of legitimate, unauthorized, cross-tenant, and
administrator testing principals with isolated credentials.
"""
from __future__ import annotations

import secrets
from typing import Any, Dict, Optional

from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal


class PrincipalManager:
    """Manages creation and credential isolation for test principals."""

    def __init__(self, prefix: str = "al_test") -> None:
        self.prefix = prefix

    def create_principal(
        self,
        label: str,
        auth_kind: AuthKind = AuthKind.BASIC,
        username: Optional[str] = None,
        tenant_id: Optional[str] = None,
        is_admin: bool = False,
    ) -> Principal:
        """Synthesizes a test principal with controlled credentials.
        
        Labels:
          - 'anonymous' / 'none': Unauthenticated principal.
          - 'owner' / 'legitimate': Resource owner.
          - 'cross_tenant': User in another tenant space.
          - 'unauthorized' / 'attacker': Unprivileged or malicious actor.
          - 'admin': Privileged administrative identity.
        """
        clean_label = label.strip().lower()
        
        if clean_label in ("anonymous", "none") or auth_kind == AuthKind.NONE:
            return Principal(label=clean_label, auth_kind=AuthKind.NONE)

        rand_suffix = secrets.token_hex(4)
        u_name = username or f"{self.prefix}_{clean_label}_{rand_suffix}"
        
        extra: Dict[str, Any] = {
            "is_admin": is_admin or clean_label == "admin",
        }
        if tenant_id:
            extra["tenant_id"] = tenant_id

        if auth_kind == AuthKind.BASIC:
            secret_pw = f"Pw-{secrets.token_hex(8)}"
            return Principal(
                label=clean_label,
                username=u_name,
                secret=secret_pw,
                auth_kind=AuthKind.BASIC,
                extra=extra,
            )
        elif auth_kind == AuthKind.BEARER:
            token = f"al_test_jwt_{secrets.token_hex(16)}"
            return Principal(
                label=clean_label,
                username=u_name,
                auth_kind=AuthKind.BEARER,
                token=token,
                extra=extra,
            )
        elif auth_kind == AuthKind.COOKIE:
            session_id = f"al_sess_{secrets.token_hex(16)}"
            secret_pw = f"Pw-{secrets.token_hex(8)}"
            return Principal(
                label=clean_label,
                username=u_name,
                secret=secret_pw,
                auth_kind=AuthKind.COOKIE,
                token=session_id,
                extra=extra,
            )
        else:
            return Principal(label=clean_label, username=u_name, auth_kind=AuthKind.NONE, extra=extra)

