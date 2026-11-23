"""Authentication middleware for real Django integration testing."""
from __future__ import annotations

import base64
from typing import Any, Optional


class AuthLineagePrincipal:
    """Represents an authenticated principal for Django request context."""

    def __init__(
        self,
        username: str,
        role: str = "user",
        tenant_id: Optional[str] = None,
        is_authenticated: bool = True,
        is_staff: bool = False,
        is_superuser: bool = False,
    ) -> None:
        self.username = username
        self.role = role
        self.tenant_id = tenant_id
        self.is_authenticated = is_authenticated
        self.is_staff = is_staff or (role in ("staff", "admin"))
        self.is_superuser = is_superuser or (role == "admin")

    def __str__(self) -> str:
        return self.username


class AnonymousPrincipal:
    username = ""
    role = "anonymous"
    tenant_id = None
    is_authenticated = False
    is_staff = False
    is_superuser = False


# Known test principals directory
PRINCIPALS = {
    "admin": AuthLineagePrincipal("admin", role="admin", tenant_id="tenant-a", is_staff=True, is_superuser=True),
    "staff_user": AuthLineagePrincipal("staff_user", role="staff", tenant_id="tenant-a", is_staff=True, is_superuser=False),
    "alice": AuthLineagePrincipal("alice", role="user", tenant_id="tenant-a"),
    "bob": AuthLineagePrincipal("bob", role="user", tenant_id="tenant-b"),
    "normal_user": AuthLineagePrincipal("normal_user", role="user", tenant_id=None),
}


def resolve_principal_from_request(request: Any) -> Any:
    # 1. X-User header
    x_user = request.headers.get("X-User") or request.META.get("HTTP_X_USER")
    if x_user and x_user in PRINCIPALS:
        return PRINCIPALS[x_user]

    # 2. Authorization header
    auth_header = request.headers.get("Authorization") or request.META.get("HTTP_AUTHORIZATION")
    if auth_header:
        if auth_header.startswith("Basic "):
            try:
                decoded = base64.b64decode(auth_header[6:]).decode("utf-8")
                user = decoded.split(":", 1)[0]
                if user in PRINCIPALS:
                    return PRINCIPALS[user]
            except Exception:
                pass
        elif auth_header.startswith("Bearer "):
            user = auth_header[7:].strip()
            if user in PRINCIPALS:
                return PRINCIPALS[user]

    return AnonymousPrincipal()

