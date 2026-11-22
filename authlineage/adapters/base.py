"""M9 — Framework adapter interface and shared helpers (Phase 4 §E2 C6/C8, §F6 M9).

An adapter is NOT 'supported' until it passes integration tests on a real application (Phase 4 §F6).
This module defines the abstract adapter interface, authentication strategies, and base helpers.
"""
from __future__ import annotations

import json
import subprocess
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable

from authlineage.adapters.exceptions import AuthenticationError
from authlineage.adapters.principal_manager import PrincipalManager
from authlineage.adapters.route_extractor import routes_from_werkzeug_map
from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal, Route, Sandbox


@runtime_checkable
class Adapter(Protocol):
    """Protocol defining framework adapter requirements for route discovery and principal management."""
    name: str

    def extract_routes(self, sandbox: Sandbox) -> List[Route]:
        """Discover the application's routes from the target or running release."""
        ...

    def create_principal(self, sandbox: Sandbox, label: str) -> Principal:
        """Create (or return) a test principal with the given role label."""
        ...

    def login(self, sandbox: Sandbox, principal: Principal) -> Principal:
        """Return a principal populated with whatever auth material requests need (token/cookie)."""
        ...

    def health_ok(self, sandbox: Sandbox) -> bool:
        """Verify that the target sandbox is healthy and responding to requests."""
        ...


class AuthenticationStrategy(ABC):
    """Abstract strategy for performing and validating user authentication."""

    @abstractmethod
    def authenticate(self, sandbox: Sandbox, principal: Principal) -> Principal:
        """Authenticates a principal against the target application and returns populated tokens."""


class NoAuthStrategy(AuthenticationStrategy):
    """Strategy for unauthenticated public requests."""

    def authenticate(self, sandbox: Sandbox, principal: Principal) -> Principal:
        return principal


class BasicAuthStrategy(AuthenticationStrategy):
    """Strategy for HTTP Basic Authentication."""

    def __init__(self, probe_endpoint: str = "/api/health") -> None:
        self.probe_endpoint = probe_endpoint

    def authenticate(self, sandbox: Sandbox, principal: Principal) -> Principal:
        if principal.auth_kind == AuthKind.NONE or not principal.username or not principal.secret:
            return principal
        # In a real environment, verify against a known endpoint
        return principal


class BearerTokenStrategy(AuthenticationStrategy):
    """Strategy for JWT / Bearer token authentication."""

    def authenticate(self, sandbox: Sandbox, principal: Principal) -> Principal:
        if not principal.token:
            raise AuthenticationError(f"Principal '{principal.label}' has no bearer token.")
        return principal


class CookieSessionStrategy(AuthenticationStrategy):
    """Strategy for CSRF-protected session cookie login flows."""

    def authenticate(self, sandbox: Sandbox, principal: Principal) -> Principal:
        if not principal.token and not principal.secret:
            raise AuthenticationError(f"Principal '{principal.label}' lacks session credentials.")
        return principal


def docker_exec_python(container: str, script: str, timeout: int = 60) -> str:
    """Run a Python snippet INSIDE a container using its app venv, return stdout."""
    p = subprocess.run(
        ["docker", "exec", "-e", "HTTPS_PROXY=", "-e", "https_proxy=", container,
         "/opt/app/bin/python", "-c", script],
        capture_output=True, text=True, timeout=timeout,
    )
    if p.returncode != 0:
        raise RuntimeError(f"introspection failed in {container}:\n{p.stdout}\n{p.stderr}")
    return p.stdout


def parse_route_json(blob: str) -> List[Route]:
    """Parse JSON route output from introspection scripts into Route objects."""
    return [Route(**r) for r in json.loads(blob)]
