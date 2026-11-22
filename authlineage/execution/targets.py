"""Execution targets for in-process test client and sandboxed HTTP probing."""
from __future__ import annotations

import base64
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Set
from urllib.parse import urlparse

import httpx

from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal
from authlineage.execution.exceptions import (
    ConnectionExecutionError,
    StateRestorationError,
    TimeoutExecutionError,
    UnsafeTargetError,
)
from authlineage.execution.safety import assert_sandbox_host


@dataclass
class Observation:
    """Captured HTTP response and execution metadata from an authorization probe."""
    status: int
    body_text: str
    json: Optional[Any] = None
    headers: Dict[str, str] = field(default_factory=dict)
    error: Optional[str] = None            # "AUTHN", "TIMEOUT", "5xx", "CONN", None
    duration_ms: float = 0.0
    principal_label: Optional[str] = None


@dataclass
class RestorationResult:
    """Outcome of an application state restoration verification."""
    success: bool
    duration_s: float
    error: Optional[str] = None


def _principal_headers(principal: Principal) -> Dict[str, str]:
    """Builds authorization headers without logging or exposing credentials in telemetry."""
    if principal.auth_kind == AuthKind.NONE:
        return {}
    if principal.auth_kind == AuthKind.BASIC:
        if principal.username and principal.secret:
            tok = base64.b64encode(f"{principal.username}:{principal.secret}".encode("utf-8")).decode("utf-8")
            return {"Authorization": f"Basic {tok}"}
        return {}
    if principal.auth_kind == AuthKind.COOKIE and principal.token:
        return {"Cookie": f"sessionid={principal.token}"}
    if principal.auth_kind == AuthKind.BEARER and principal.token:
        return {"Authorization": f"Bearer {principal.token}"}
    return {}


class ExecutionTarget(ABC):
    """Abstract interface for sending probes and managing state lifecycle."""

    @abstractmethod
    def send(
        self,
        method: str,
        path: str,
        principal: Principal,
        body: Optional[Dict[str, Any]] = None,
    ) -> Observation:
        """Sends an HTTP request to the target application."""

    @abstractmethod
    def snapshot(self) -> Any:
        """Captures clean application state before probe execution."""

    @abstractmethod
    def restore(self, snap: Any) -> RestorationResult:
        """Restores clean application state after probe execution."""


class InProcessTarget(ExecutionTarget):
    """Drives an in-process Flask application directly via WSGI test client."""

    def __init__(self, app: Any, store: Optional[Any] = None) -> None:
        self.app = app
        self.client = app.test_client() if hasattr(app, "test_client") else app
        self.store = store

    def send(
        self,
        method: str,
        path: str,
        principal: Principal,
        body: Optional[Dict[str, Any]] = None,
    ) -> Observation:
        headers = _principal_headers(principal)
        # Controlled benchmark supports X-User header for rapid auth simulation
        if principal.username:
            headers["X-User"] = principal.username

        t0 = time.monotonic()
        try:
            resp = self.client.open(
                path,
                method=method.upper(),
                json=body,
                headers=headers,
            )
        except Exception as exc:
            duration_ms = (time.monotonic() - t0) * 1000.0
            return Observation(
                status=0,
                body_text="",
                error=f"CONN:{exc}",
                duration_ms=duration_ms,
                principal_label=principal.label,
            )

        duration_ms = (time.monotonic() - t0) * 1000.0
        text = resp.get_data(as_text=True)

        err: Optional[str] = None
        if resp.status_code == 401:
            err = "AUTHN"
        elif resp.status_code >= 500:
            err = "5xx"

        js: Optional[Any] = None
        try:
            js = resp.get_json()
        except Exception:
            pass

        return Observation(
            status=resp.status_code,
            body_text=text,
            json=js,
            headers=dict(resp.headers),
            error=err,
            duration_ms=duration_ms,
            principal_label=principal.label,
        )

    def snapshot(self) -> Any:
        """Captures in-memory store state."""
        return self.store.snapshot() if self.store and hasattr(self.store, "snapshot") else None

    def restore(self, snap: Any) -> RestorationResult:
        """Restores in-memory store state."""
        if self.store is None or snap is None:
            return RestorationResult(success=True, duration_s=0.0)
        t0 = time.monotonic()
        try:
            self.store.restore(snap)
            duration_s = time.monotonic() - t0
            return RestorationResult(success=True, duration_s=duration_s)
        except Exception as exc:
            duration_s = time.monotonic() - t0
            return RestorationResult(success=False, duration_s=duration_s, error=str(exc))


class SandboxHttpTarget(ExecutionTarget):
    """Real HTTP target restricted strictly to sandbox, loopback, and private hosts."""

    def __init__(
        self,
        base_url: str,
        allow_hosts: Optional[Set[str]] = None,
        timeout: float = 10.0,
        store: Optional[Any] = None,
    ) -> None:
        assert_sandbox_host(base_url, allow_hosts)
        self.base_url = base_url.rstrip("/")
        self.allow_hosts = allow_hosts
        self.timeout = timeout
        self.store = store

    def send(
        self,
        method: str,
        path: str,
        principal: Principal,
        body: Optional[Dict[str, Any]] = None,
    ) -> Observation:
        target_url = self.base_url + path
        # Re-check sandbox safety prior to EVERY request
        assert_sandbox_host(target_url, self.allow_hosts)

        headers = _principal_headers(principal)
        if principal.username and principal.auth_kind == AuthKind.NONE:
            headers["X-User"] = principal.username

        t0 = time.monotonic()

        def _on_redirect(request: httpx.Request) -> None:
            # Independent validation of redirect URLs to prevent open-redirect egress bypass
            assert_sandbox_host(str(request.url), self.allow_hosts)

        try:
            with httpx.Client(
                timeout=self.timeout,
                trust_env=False,
                event_hooks={"request": [_on_redirect]},
            ) as client:
                r = client.request(
                    method.upper(),
                    target_url,
                    json=body,
                    headers=headers,
                )
        except UnsafeTargetError:
            raise
        except httpx.TimeoutException:
            duration_ms = (time.monotonic() - t0) * 1000.0
            return Observation(
                status=0,
                body_text="",
                error="TIMEOUT",
                duration_ms=duration_ms,
                principal_label=principal.label,
            )
        except Exception as exc:
            duration_ms = (time.monotonic() - t0) * 1000.0
            return Observation(
                status=0,
                body_text="",
                error=f"CONN:{exc}",
                duration_ms=duration_ms,
                principal_label=principal.label,
            )

        duration_ms = (time.monotonic() - t0) * 1000.0
        err: Optional[str] = "AUTHN" if r.status_code == 401 else ("5xx" if r.status_code >= 500 else None)
        js: Optional[Any] = None
        try:
            js = r.json()
        except Exception:
            pass

        return Observation(
            status=r.status_code,
            body_text=r.text,
            json=js,
            headers=dict(r.headers),
            error=err,
            duration_ms=duration_ms,
            principal_label=principal.label,
        )

    def snapshot(self) -> Any:
        return self.store.snapshot() if self.store and hasattr(self.store, "snapshot") else None

    def restore(self, snap: Any) -> RestorationResult:
        if self.store is None or snap is None:
            return RestorationResult(success=True, duration_s=0.0)
        t0 = time.monotonic()
        try:
            self.store.restore(snap)
            duration_s = time.monotonic() - t0
            return RestorationResult(success=True, duration_s=duration_s)
        except Exception as exc:
            duration_s = time.monotonic() - t0
            return RestorationResult(success=False, duration_s=duration_s, error=str(exc))

