"""M9 — Framework adapter interface and shared helpers (Phase 4 §E2 C6/C8, §F6 M9).

An adapter is NOT 'supported' until it passes integration tests on a real application (Phase 4 §F6).
This module defines the interface and the framework-agnostic pieces; concrete adapters live alongside.
"""
from __future__ import annotations

import json
import subprocess
from typing import Protocol, runtime_checkable

from authlineage.core.models import Principal, Route, Sandbox


@runtime_checkable
class Adapter(Protocol):
    name: str

    def extract_routes(self, sandbox: Sandbox) -> list[Route]:
        """Discover the application's routes from the running release."""

    def create_principal(self, sandbox: Sandbox, label: str) -> Principal:
        """Create (or return) a test principal with the given role label."""

    def login(self, sandbox: Sandbox, principal: Principal) -> Principal:
        """Return a principal populated with whatever auth material requests need (token/cookie)."""

    def health_ok(self, sandbox: Sandbox) -> bool:
        ...


def docker_exec_python(container: str, script: str, timeout: int = 60) -> str:
    """Run a Python snippet INSIDE a container using its app venv, return stdout.

    Used for framework introspection (the running app knows its own routes). Never used to reach the
    network; the container is on an internal network.
    """
    p = subprocess.run(
        ["docker", "exec", "-e", "HTTPS_PROXY=", "-e", "https_proxy=", container,
         "/opt/app/bin/python", "-c", script],
        capture_output=True, text=True, timeout=timeout,
    )
    if p.returncode != 0:
        raise RuntimeError(f"introspection failed in {container}:\n{p.stdout}\n{p.stderr}")
    return p.stdout


def routes_from_werkzeug_map(rules) -> list[Route]:
    """Pure extractor: Werkzeug/Flask URL map rules -> normalised Route list.

    Each rule yields one Route per concrete HTTP method (HEAD/OPTIONS auto-methods dropped). Path
    converters like ``<int:id>`` are normalised to ``{id}``; the parameter role is left 'unknown'
    here (role inference happens later in SRE).
    """
    import re

    out: list[Route] = []
    for rule in rules:
        path = re.sub(r"<(?:[^:<>]+:)?([^<>]+)>", r"{\1}", rule.rule)
        methods = sorted((rule.methods or set()) - {"HEAD", "OPTIONS"})
        for m in methods:
            out.append(Route(method=m, path_template=path, handler=rule.endpoint,
                             source="introspection"))
    return out


def parse_route_json(blob: str) -> list[Route]:
    """Parse the JSON an in-container introspection script prints into Route objects."""
    return [Route(**r) for r in json.loads(blob)]
