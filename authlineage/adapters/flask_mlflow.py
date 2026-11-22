"""Flask adapter specialised for the MLflow tracking server (Phase 4 §F6 M9).

MLflow serves a FastAPI app that mounts the tracking WSGI app and the basic-auth Flask app. For
authorization work we care about the auth-enforced tracking/registry routes. Route inventory is done
by introspecting the app INSIDE the container (the app knows its own URL map); principals are MLflow
users created through the basic-auth admin API.

NOTE: the single-tenant MLflow permission model has owner vs. non-owner (per-experiment permissions),
which is enough for BOLA-style checks on logged-model artifacts (the GHSA-46r5-x6jq-v8g6 fix). It has
no tenant concept, so 'same-tenant'/'other-tenant' labels collapse to 'other user'.
"""
from __future__ import annotations

import secrets

import httpx

from authlineage.adapters.base import docker_exec_python, parse_route_json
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

ADMIN = Principal(label="admin", username="admin", secret="AuthLineageSandbox-admin-1", auth_kind="basic")


class FlaskMlflowAdapter:
    name = "flask-mlflow@0.1"

    def __init__(self, admin: Principal = ADMIN):
        self.admin = admin

    def health_ok(self, sandbox: Sandbox) -> bool:
        with httpx.Client(timeout=5, trust_env=False) as c:
            return c.get(sandbox.base_url + "/health").status_code < 500

    def extract_routes(self, sandbox: Sandbox) -> list[Route]:
        return parse_route_json(docker_exec_python(sandbox.container_name, _INTROSPECT))

    def create_principal(self, sandbox: Sandbox, label: str) -> Principal:
        if label in ("anonymous", "none"):
            return Principal(label=label, auth_kind="none")
        if label == "admin":
            return self.admin
        username = f"al_{label}_{secrets.token_hex(3)}"
        password = "Pw-" + secrets.token_hex(8)
        with httpx.Client(base_url=sandbox.base_url, timeout=10, trust_env=False) as c:
            r = c.post("/api/2.0/mlflow/users/create", json={"username": username, "password": password},
                       auth=(self.admin.username, self.admin.secret))
            if r.status_code >= 400:
                raise RuntimeError(f"user create failed ({r.status_code}): {r.text[:200]}")
        return Principal(label=label, username=username, secret=password, auth_kind="basic")

    def login(self, sandbox: Sandbox, principal: Principal) -> Principal:
        # Basic auth needs no session; verify the credential works against a benign endpoint.
        if principal.auth_kind == "none":
            return principal
        with httpx.Client(base_url=sandbox.base_url, timeout=10, trust_env=False) as c:
            r = c.get("/api/2.0/mlflow/experiments/search", params={"max_results": 1},
                      auth=(principal.username, principal.secret))
            if r.status_code == 401:
                raise RuntimeError(f"login failed for {principal.username}")
        return principal
