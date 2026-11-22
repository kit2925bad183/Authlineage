"""Flask adapter supporting local Flask applications and containerized MLflow (Phase 4 §F6 M9).

Inspects Werkzeug URL maps directly for local fixtures or in-process apps, and
introspects MLflow tracking server instances inside containers when available.
"""
from __future__ import annotations

import secrets
from typing import Any, List, Optional

import httpx

from authlineage.adapters.base import (
    AuthenticationStrategy,
    BasicAuthStrategy,
    docker_exec_python,
    parse_route_json,
    routes_from_werkzeug_map,
)
from authlineage.adapters.exceptions import AuthenticationError, RouteExtractionError
from authlineage.adapters.principal_manager import PrincipalManager
from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal, Route, Sandbox

# Introspection run inside the container: dump the tracking app's Werkzeug URL map as JSON.
_INTROSPECT = r"""
import json, re
routes = []
try:
    from mlflow.server import app as flask_app  # WSGI Flask app for the tracking server
    for rule in flask_app.url_map.iter_rules():
        path = re.sub(r'<(?:[^:<>]+:)?([^<>]+)>', r'{\1}', rule.rule)
        for m in sorted((rule.methods or set()) - {'HEAD', 'OPTIONS'}):
            routes.append({'method': m, 'path_template': path, 'handler': rule.endpoint,
                           'source': 'introspection'})
except Exception as e:
    routes = [{'method': 'GET', 'path_template': '__introspection_error__',
               'handler': str(e), 'source': 'introspection', 'confidence': 0.0}]
print(json.dumps(routes))
"""

ADMIN = Principal(
    label="admin",
    username="admin",
    secret="AuthLineageSandbox-admin-1",
    auth_kind=AuthKind.BASIC,
)


class FlaskMlflowAdapter:
    """Flask framework adapter with local introspection and MLflow tracking server support."""
    name = "flask-mlflow@0.1"

    def __init__(
        self,
        admin: Principal = ADMIN,
        app: Optional[Any] = None,
        auth_strategy: Optional[AuthenticationStrategy] = None,
    ):
        self.admin = admin
        self.app = app
        self.auth_strategy = auth_strategy or BasicAuthStrategy()
        self.principal_manager = PrincipalManager(prefix="flask_test")

    def health_ok(self, sandbox: Optional[Sandbox] = None) -> bool:
        """Verifies target application health."""
        if self.app is not None:
            return True
        if sandbox and sandbox.base_url:
            try:
                with httpx.Client(timeout=5, trust_env=False) as c:
                    return c.get(sandbox.base_url + "/health").status_code < 500
            except Exception:
                return False
        return True

    def extract_routes(self, sandbox: Optional[Sandbox] = None) -> List[Route]:
        """Extracts route inventory from local Flask app or containerized MLflow instance."""
        # 1. Local Flask app introspection (in-process / fixture)
        if self.app is not None and hasattr(self.app, "url_map"):
            return routes_from_werkzeug_map(self.app.url_map.iter_rules())

        # 2. Containerized MLflow introspection
        if sandbox and sandbox.container_name:
            try:
                stdout = docker_exec_python(sandbox.container_name, _INTROSPECT)
                return parse_route_json(stdout)
            except Exception as exc:
                raise RouteExtractionError(f"Containerized route extraction failed: {exc}") from exc

        raise RouteExtractionError(
            "Flask adapter requires either a local 'app' instance or a running sandbox container."
        )

    def create_principal(self, sandbox: Optional[Sandbox], label: str) -> Principal:
        """Synthesizes or registers a test principal."""
        if label in ("anonymous", "none"):
            return Principal(label=label, auth_kind=AuthKind.NONE)
        if label == "admin":
            return self.admin

        # If live sandbox with MLflow API is available
        if sandbox and sandbox.base_url and not self.app:
            username = f"al_{label}_{secrets.token_hex(3)}"
            password = "Pw-" + secrets.token_hex(8)
            try:
                with httpx.Client(base_url=sandbox.base_url, timeout=10, trust_env=False) as c:
                    r = c.post(
                        "/api/2.0/mlflow/users/create",
                        json={"username": username, "password": password},
                        auth=(self.admin.username, self.admin.secret or ""),
                    )
                    if r.status_code >= 400:
                        raise AuthenticationError(f"MLflow user create failed ({r.status_code}): {r.text[:200]}")
                return Principal(label=label, username=username, secret=password, auth_kind=AuthKind.BASIC)
            except Exception as exc:
                raise AuthenticationError(f"Failed to create principal on MLflow: {exc}") from exc

        # Default local principal synthesis
        return self.principal_manager.create_principal(label=label, auth_kind=AuthKind.BASIC)

    def login(self, sandbox: Optional[Sandbox], principal: Principal) -> Principal:
        """Authenticates a test principal."""
        if principal.auth_kind == AuthKind.NONE:
            return principal

        if sandbox and sandbox.base_url and not self.app:
            try:
                with httpx.Client(base_url=sandbox.base_url, timeout=10, trust_env=False) as c:
                    r = c.get(
                        "/api/2.0/mlflow/experiments/search",
                        params={"max_results": 1},
                        auth=(principal.username or "", principal.secret or ""),
                    )
                    if r.status_code == 401:
                        raise AuthenticationError(f"Login failed for {principal.username}")
            except Exception as exc:
                raise AuthenticationError(f"Login request failed: {exc}") from exc

        return self.auth_strategy.authenticate(sandbox or Sandbox(sandbox_id="local"), principal)
