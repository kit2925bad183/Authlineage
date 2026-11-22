"""Django adapter specialised for Wagtail (Phase 4 §F6 M9).

Route inventory is done by resolving Django's URLconf inside the container. Principals are Django
users created through the ORM via ``manage.py shell``; login uses the session-cookie flow against the
admin login form (CSRF-aware).
"""
from __future__ import annotations

import json
import re
import secrets
import subprocess

import httpx

from authlineage.core.models import Principal, Route, Sandbox

# Walk the root URLconf and emit one route per pattern. Django patterns carry no HTTP method, so we
# record method 'ANY' (method refinement happens in later stages via OPTIONS/handler inspection).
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
        capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"manage.py shell failed in {container}:\n{p.stdout}\n{p.stderr}")
    return p.stdout


class DjangoWagtailAdapter:
    name = "django-wagtail@0.1"

    def health_ok(self, sandbox: Sandbox) -> bool:
        with httpx.Client(timeout=5, trust_env=False) as c:
            return c.get(sandbox.base_url + "/admin/login/").status_code < 500

    def extract_routes(self, sandbox: Sandbox) -> list[Route]:
        out = subprocess.run(
            ["docker", "exec", "-w", "/site", sandbox.container_name, "/opt/app/bin/python", "-c", _INTROSPECT],
            capture_output=True, text=True, timeout=90)
        if out.returncode != 0:
            raise RuntimeError(f"route introspection failed:\n{out.stdout}\n{out.stderr}")
        return [Route(**r) for r in json.loads(out.stdout.strip().splitlines()[-1])]

    def create_principal(self, sandbox: Sandbox, label: str) -> Principal:
        if label in ("anonymous", "none"):
            return Principal(label=label, auth_kind="none")
        username = f"al_{label}_{secrets.token_hex(3)}"
        password = "Pw-" + secrets.token_hex(8)
        is_super = "True" if label == "admin" else "False"
        code = (f"from django.contrib.auth import get_user_model as g;U=g();"
                f"u=U.objects.create_user('{username}',password='{password}');"
                f"u.is_staff={is_super};u.is_superuser={is_super};u.save();print('OK')")
        if "OK" not in _manage_shell(sandbox.container_name, code):
            raise RuntimeError(f"user create failed for {username}")
        return Principal(label=label, username=username, secret=password, auth_kind="cookie",
                         extra={"is_staff": label == "admin"})

    def login(self, sandbox: Sandbox, principal: Principal) -> Principal:
        if principal.auth_kind == "none":
            return principal
        with httpx.Client(base_url=sandbox.base_url, timeout=10, trust_env=False, follow_redirects=False) as c:
            r = c.get("/admin/login/")
            m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', r.text)
            if not m:
                raise RuntimeError("could not find CSRF token on login page")
            data = {"username": principal.username, "password": principal.secret,
                    "csrfmiddlewaretoken": m.group(1), "next": "/admin/"}
            r = c.post("/admin/login/", data=data, headers={"Referer": sandbox.base_url + "/admin/login/"})
            cookies = dict(c.cookies)
            if "sessionid" not in cookies:
                raise RuntimeError(f"login failed for {principal.username} (status {r.status_code})")
        principal.token = cookies["sessionid"]
        principal.extra["cookies"] = cookies
        return principal
