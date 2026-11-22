"""M5 — execution engine (Phase 4 §E2 C8, §D2 safety).

A Target sends one authorization probe and returns an Observation. Two implementations:
  * InProcessTarget — drives a generated benchmark app via the Flask test client (deterministic);
  * SandboxHttpTarget — real HTTP, but REFUSES any host that is not a sandbox/private address.

Safety (Phase 4 §D2, SECURITY.md): the HTTP target's host allow-list is the hard guarantee that probes
never reach a production or public system. Non-sandbox hosts raise ``UnsafeTargetError``.
"""
from __future__ import annotations

import ipaddress
import socket
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse

from authlineage.core.models import Principal


class UnsafeTargetError(RuntimeError):
    pass


@dataclass
class Observation:
    status: int
    body_text: str
    json: Optional[object] = None
    headers: dict = field(default_factory=dict)
    error: Optional[str] = None            # "AUTHN", "TIMEOUT", "5xx", "CONN", None


def _principal_headers(principal: Principal) -> dict:
    if principal.auth_kind == "none":
        return {}
    if principal.auth_kind == "basic":
        import base64
        tok = base64.b64encode(f"{principal.username}:{principal.secret}".encode()).decode()
        return {"Authorization": f"Basic {tok}"}
    if principal.auth_kind in ("cookie",) and principal.token:
        return {"Cookie": f"sessionid={principal.token}"}
    if principal.auth_kind == "bearer" and principal.token:
        return {"Authorization": f"Bearer {principal.token}"}
    # Controlled benchmark uses an X-User header for its test-only auth.
    return {}


class InProcessTarget:
    """Drives a generated benchmark Flask app. Auth is the test-only X-User header."""

    def __init__(self, app, store=None):
        self.client = app.test_client()
        self.store = store

    def send(self, method: str, path: str, principal: Principal, body: Optional[dict] = None) -> Observation:
        headers = {}
        if principal.username:
            headers["X-User"] = principal.username
        try:
            resp = self.client.open(path, method=method.upper(), json=body, headers=headers)
        except Exception as e:  # pragma: no cover
            return Observation(status=0, body_text="", error=f"CONN:{e}")
        text = resp.get_data(as_text=True)
        err = None
        if resp.status_code == 401:
            err = "AUTHN"
        elif resp.status_code >= 500:
            err = "5xx"
        js = None
        try:
            js = resp.get_json()
        except Exception:
            pass
        return Observation(status=resp.status_code, body_text=text, json=js, headers=dict(resp.headers), error=err)

    def snapshot(self):
        return self.store.snapshot() if self.store else None

    def restore(self, snap):
        if self.store is not None and snap is not None:
            self.store.restore(snap)


def assert_sandbox_host(url: str, extra_allow: Optional[set[str]] = None) -> None:
    """Raise unless the URL's host is loopback, a private/link-local address, or explicitly allowed."""
    host = urlparse(url).hostname
    if host is None:
        raise UnsafeTargetError(f"no host in URL: {url}")
    if extra_allow and host in extra_allow:
        return
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        try:
            ip = ipaddress.ip_address(socket.gethostbyname(host))
        except Exception as e:
            raise UnsafeTargetError(f"cannot resolve host {host!r} to verify it is a sandbox: {e}")
    if not (ip.is_private or ip.is_loopback or ip.is_link_local):
        raise UnsafeTargetError(
            f"refusing to probe non-sandbox host {host} ({ip}). Probes may only target local/sandbox "
            f"containers (SECURITY.md).")


class SandboxHttpTarget:
    """Real HTTP target, restricted to sandbox/private hosts."""

    def __init__(self, base_url: str, allow_hosts: Optional[set[str]] = None, timeout: float = 10.0):
        assert_sandbox_host(base_url, allow_hosts)
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def send(self, method: str, path: str, principal: Principal, body: Optional[dict] = None) -> Observation:
        import httpx
        assert_sandbox_host(self.base_url + path)       # re-check on every call
        headers = _principal_headers(principal)
        if principal.username and principal.auth_kind == "none":
            headers["X-User"] = principal.username
        try:
            with httpx.Client(timeout=self.timeout, trust_env=False) as c:
                r = c.request(method.upper(), self.base_url + path, json=body, headers=headers)
        except httpx.TimeoutException:
            return Observation(status=0, body_text="", error="TIMEOUT")
        except Exception as e:
            return Observation(status=0, body_text="", error=f"CONN:{e}")
        err = "AUTHN" if r.status_code == 401 else ("5xx" if r.status_code >= 500 else None)
        js = None
        try:
            js = r.json()
        except Exception:
            pass
        return Observation(status=r.status_code, body_text=r.text, json=js, headers=dict(r.headers), error=err)
