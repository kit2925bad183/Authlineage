"""Django adapter supporting local Django URL configurations and containerized Wagtail (Phase 4 §F6 M9).

Inspects Django urlpatterns directly for local fixtures or in-process apps, and
introspects Wagtail instances inside containers when available.
"""
from __future__ import annotations

import json
import re
import secrets
import subprocess
from typing import Any, Iterable, List, Optional

import httpx

from authlineage.adapters.base import (
    AuthenticationStrategy,
    CookieSessionStrategy,
)
from authlineage.adapters.exceptions import AuthenticationError, RouteExtractionError
from authlineage.adapters.principal_manager import PrincipalManager
from authlineage.adapters.route_extractor import walk_django_urlpatterns
from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal, Route, Sandbox

# Introspection script run inside the container to walk Django URLconf
_INTROSPECT = r"""
import json, os, re, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'alsite.settings.dev')
django.setup()
from django.urls import get_resolver
from django.urls.resolvers import URLPattern, URLResolver

def walk(resolver, prefix=''):
    out = []
    for p in resolver.url_patterns:
        if isinstance(p, URLResolver):
            out += walk(p, prefix + str(p.pattern))
        elif isinstance(p, URLPattern):
            raw = prefix + str(p.pattern)
            path = '/' + re.sub(r'\(\?P<([^>]+)>[^)]*\)', r'{\1}', raw).lstrip('^').rstrip('$')
            path = re.sub(r'\\\.', '.', path)
            handler = getattr(p.callback, '__module__', '') + '.' + getattr(p.callback, '__qualname__', str(p.callback))
            out.append({'method': 'ANY', 'path_template': path, 'handler': handler, 'source': 'introspection'})
    return out

try:
    print(json.dumps(walk(get_resolver())))
except Exception as e:
    print(json.dumps([{'method':'ANY','path_template':'__introspection_error__','handler':str(e),'source':'introspection','confidence':0.0}]))
"""


def _manage_shell(container: str, code: str, timeout: int = 60) -> str:
    p = subprocess.run(
        ["docker", "exec", "-e", "HTTPS_PROXY=", "-e", "https_proxy=", "-w", "/site", container,
         "/opt/app/bin/python", "manage.py", "shell", "-c", code],
        capture_output=True, text=True, timeout=timeout,
    )
    if p.returncode != 0:
        raise RuntimeError(f"manage.py shell failed in {container}:\n{p.stdout}\n{p.stderr}")
    return p.stdout


class DjangoWagtailAdapter:
    """Django framework adapter with URL pattern traversal and Wagtail container support."""
    name = "django-wagtail@0.1"

    def __init__(
        self,
        urlpatterns: Optional[Iterable[Any]] = None,
        auth_strategy: Optional[AuthenticationStrategy] = None,
    ):
        self.urlpatterns = urlpatterns
        self.auth_strategy = auth_strategy or CookieSessionStrategy()
        self.principal_manager = PrincipalManager(prefix="django_test")

    def health_ok(self, sandbox: Optional[Sandbox] = None) -> bool:
        """Verifies Django application health."""
        if self.urlpatterns is not None:
            return True
        if sandbox and sandbox.base_url:
            try:
                with httpx.Client(timeout=5, trust_env=False) as c:
                    return c.get(sandbox.base_url + "/admin/login/").status_code < 500
            except Exception:
                return False
        return True

    def extract_routes(self, sandbox: Optional[Sandbox] = None) -> List[Route]:
        """Extracts route inventory from local urlpatterns or containerized Wagtail instance."""
        # 1. Local Django urlpatterns inspection (in-process / fixture)
        if self.urlpatterns is not None:
            return walk_django_urlpatterns(self.urlpatterns)

        # 2. Containerized Wagtail introspection
        if sandbox and sandbox.container_name:
            out = subprocess.run(
                ["docker", "exec", "-w", "/site", sandbox.container_name, "/opt/app/bin/python", "-c", _INTROSPECT],
                capture_output=True, text=True, timeout=90,
            )
            if out.returncode != 0:
                raise RouteExtractionError(f"Route introspection failed: {out.stdout}\n{out.stderr}")
            return [Route(**r) for r in json.loads(out.stdout.strip().splitlines()[-1])]

        raise RouteExtractionError(
            "Django adapter requires either local 'urlpatterns' or a running sandbox container."
        )

    def create_principal(self, sandbox: Optional[Sandbox], label: str) -> Principal:
        """Synthesizes or registers a test principal."""
        if label in ("anonymous", "none"):
            return Principal(label=label, auth_kind=AuthKind.NONE)

        # If live containerized Wagtail with manage.py shell
        if sandbox and sandbox.container_name and not self.urlpatterns:
            username = f"al_{label}_{secrets.token_hex(3)}"
            password = "Pw-" + secrets.token_hex(8)
            is_super = "True" if label == "admin" else "False"
            code = (
                f"from django.contrib.auth import get_user_model as g;U=g();"
                f"u=U.objects.create_user('{username}',password='{password}');"
                f"u.is_staff={is_super};u.is_superuser={is_super};u.save();print('OK')"
            )
            if "OK" not in _manage_shell(sandbox.container_name, code):
                raise AuthenticationError(f"User creation failed for {username}")
            return Principal(
                label=label,
                username=username,
                secret=password,
                auth_kind=AuthKind.COOKIE,
                extra={"is_staff": label == "admin"},
            )

        # Default local principal synthesis
        return self.principal_manager.create_principal(label=label, auth_kind=AuthKind.COOKIE)

    def login(self, sandbox: Optional[Sandbox], principal: Principal) -> Principal:
        """Authenticates a test principal."""
        if principal.auth_kind == AuthKind.NONE:
            return principal

        if sandbox and sandbox.base_url and not self.urlpatterns:
            try:
                with httpx.Client(base_url=sandbox.base_url, timeout=10, trust_env=False, follow_redirects=False) as c:
                    r = c.get("/admin/login/")
                    m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', r.text)
                    if not m:
                        raise AuthenticationError("Could not find CSRF token on login page")
                    data = {
                        "username": principal.username,
                        "password": principal.secret,
                        "csrfmiddlewaretoken": m.group(1),
                        "next": "/admin/",
                    }
                    r = c.post("/admin/login/", data=data, headers={"Referer": sandbox.base_url + "/admin/login/"})
                    cookies = dict(c.cookies)
                    if "sessionid" not in cookies:
                        raise AuthenticationError(f"Login failed for {principal.username} (status {r.status_code})")
                principal.token = cookies["sessionid"]
            except Exception as exc:
                raise AuthenticationError(f"Login request failed: {exc}") from exc

        return self.auth_strategy.authenticate(sandbox or Sandbox(sandbox_id="local"), principal)
