"""Application Onboarding Service for AuthLineage.

Provides automated connectivity probing, framework detection, route introspection,
principal authentication testing, and project creation within sandbox boundaries.
"""
from __future__ import annotations

import json
import socket
import time
import urllib.parse
import urllib.request
import uuid
from typing import Any, Dict, List, Optional

from authlineage.security.guard import validate_target_url
from authlineage.storage.db import db, _utcnow


class OnboardingService:
    """Manages the step-by-step onboarding of external or local web applications."""

    def probe_target(self, target_url: str) -> Dict[str, Any]:
        """Verify reachability of target within sandbox boundaries and detect framework hints."""
        # 1. Enforce sandbox boundary (no public internet or metadata endpoints)
        validate_target_url(target_url)

        parsed = urllib.parse.urlparse(target_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or (443 if parsed.scheme == "https" else 80)

        # 2. Check TCP connectivity
        start_time = time.time()
        try:
            with socket.create_connection((host, port), timeout=3.0):
                tcp_ok = True
        except Exception as e:
            return {
                "reachable": False,
                "target_url": target_url,
                "error": f"TCP connection failed to {host}:{port}: {str(e)}",
                "detected_framework": "unknown",
                "latency_ms": 0.0,
            }

        # 3. HTTP Probe
        req = urllib.request.Request(
            target_url,
            headers={"User-Agent": "AuthLineage-Onboarding-Probe/1.0", "Accept": "*/*"}
        )
        http_status = None
        server_header = ""
        framework = "generic"

        try:
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                http_status = resp.status
                headers = dict(resp.headers)
                server_header = headers.get("server", "").lower()
                powered_by = headers.get("x-powered-by", "").lower()
        except urllib.error.HTTPError as e:
            http_status = e.code
            headers = dict(e.headers)
            server_header = headers.get("server", "").lower()
            powered_by = headers.get("x-powered-by", "").lower()
        except Exception as e:
            return {
                "reachable": True,
                "target_url": target_url,
                "tcp_connected": True,
                "http_status": None,
                "error": f"HTTP probe returned error: {str(e)}",
                "detected_framework": "generic",
                "latency_ms": round((time.time() - start_time) * 1000, 2),
            }

        elapsed_ms = round((time.time() - start_time) * 1000, 2)

        # Heuristic framework detection
        if "werkzeug" in server_header or "flask" in server_header:
            framework = "flask"
        elif "gunicorn" in server_header or "django" in server_header or "csrftoken" in str(headers):
            framework = "django"
        elif "uvicorn" in server_header or "fastapi" in server_header:
            framework = "fastapi"
        elif "express" in powered_by or "node" in server_header:
            framework = "express"

        return {
            "reachable": True,
            "target_url": target_url,
            "tcp_connected": True,
            "http_status": http_status,
            "server_header": server_header,
            "detected_framework": framework,
            "latency_ms": elapsed_ms,
        }

    def introspect_routes(self, target_url: str, openapi_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """Introspect routes from target URL via OpenAPI / schema endpoint or fallback standard endpoints."""
        validate_target_url(target_url)

        paths_to_try = [openapi_path] if openapi_path else [
            "/openapi.json",
            "/api/v1/openapi.json",
            "/swagger.json",
            "/api/schema/",
        ]

        base = target_url.rstrip("/")
        for path in paths_to_try:
            if not path:
                continue
            url = f"{base}/{path.lstrip('/')}"
            try:
                req = urllib.request.Request(url, headers={"Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=3.0) as resp:
                    if resp.status == 200:
                        data = json.loads(resp.read().decode("utf-8"))
                        if "paths" in data and isinstance(data["paths"], dict):
                            routes = []
                            for p, methods in data["paths"].items():
                                for m, spec in methods.items():
                                    if m.upper() in ("GET", "POST", "PUT", "DELETE", "PATCH"):
                                        routes.append({
                                            "method": m.upper(),
                                            "path_template": p,
                                            "handler": spec.get("operationId") or spec.get("summary") or f"{m.lower()}_{p}",
                                            "confidence": 1.0,
                                            "source": "openapi_introspection",
                                        })
                            if routes:
                                return routes
            except Exception:
                continue

        # Fallback starter routes
        return [
            {"method": "GET", "path_template": "/api/health", "handler": "health_check", "confidence": 0.8, "source": "heuristic"},
            {"method": "GET", "path_template": "/api/users", "handler": "list_users", "confidence": 0.8, "source": "heuristic"},
            {"method": "POST", "path_template": "/api/auth/login", "handler": "login", "confidence": 0.8, "source": "heuristic"},
        ]

    def test_principal(self, target_url: str, probe_path: str, auth_kind: str, credentials: Dict[str, Any]) -> Dict[str, Any]:
        """Verify that a test principal can authenticate against target application."""
        validate_target_url(target_url)

        url = f"{target_url.rstrip('/')}/{probe_path.lstrip('/')}"
        headers = {"User-Agent": "AuthLineage-Principal-Verifier/1.0"}

        if auth_kind == "bearer":
            token = credentials.get("token", "")
            headers["Authorization"] = f"Bearer {token}"
        elif auth_kind == "basic":
            user = credentials.get("username", "")
            pwd = credentials.get("password", "")
            import base64
            token = base64.b64encode(f"{user}:{pwd}".encode()).decode()
            headers["Authorization"] = f"Basic {token}"
        elif auth_kind == "cookie":
            headers["Cookie"] = credentials.get("cookie", "")

        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                return {
                    "success": True,
                    "status_code": resp.status,
                    "auth_confirmed": resp.status < 400,
                    "message": f"Principal authenticated successfully with HTTP {resp.status}",
                }
        except urllib.error.HTTPError as e:
            return {
                "success": e.code not in (401, 403),
                "status_code": e.code,
                "auth_confirmed": False,
                "message": f"Target responded with HTTP {e.code}",
            }
        except Exception as e:
            return {
                "success": False,
                "status_code": None,
                "auth_confirmed": False,
                "message": f"Connection error during principal verification: {str(e)}",
            }

    def complete_onboarding(self, data: Dict[str, Any], workspace_id: str) -> Dict[str, Any]:
        """Persist newly onboarded application, initial release, and discovered routes."""
        project_name = data.get("name") or "Onboarded Application"
        slug = data.get("slug") or f"app-{uuid.uuid4().hex[:8]}"
        framework = data.get("framework") or "flask"
        target_url = data.get("target_url") or "http://127.0.0.1:8000"
        routes = data.get("routes") or []
        version = data.get("version") or "v1.0.0"

        now = _utcnow()
        proj_id = f"proj-{uuid.uuid4().hex[:8]}"
        rel_id = f"rel-{uuid.uuid4().hex[:8]}"

        settings = {
            "target_url": target_url,
            "target_type": "sandbox_http",
            "onboarded_at": now,
        }

        db.execute(
            """INSERT INTO projects (id, workspace_id, name, slug, description, framework, repo_url, settings_json, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                proj_id,
                workspace_id or "default-workspace",
                project_name,
                slug,
                data.get("description") or f"Onboarded application at {target_url}",
                framework,
                target_url,
                json.dumps(settings),
                now,
                now,
            ),
        )

        db.execute(
            """INSERT INTO releases (id, project_id, version, tag, commit_hash, role, status, config_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?, 'ready', ?, ?)""",
            (rel_id, proj_id, version, version, "initial-commit", "baseline", json.dumps({"target_url": target_url}), now),
        )

        # Store routes
        for idx, r in enumerate(routes):
            r_id = f"route-{rel_id}-{idx}"
            db.execute(
                """INSERT INTO routes (id, release_id, method, path_template, handler, param_roles_json, source, confidence, raw_json, created_at)
                   VALUES (?, ?, ?, ?, ?, '{}', ?, ?, '{}', ?)""",
                (r_id, rel_id, r.get("method", "GET"), r.get("path_template", "/"), r.get("handler", "handler"), r.get("source", "onboarding"), float(r.get("confidence", 1.0)), now),
            )

        db.commit()

        return {
            "project_id": proj_id,
            "release_id": rel_id,
            "name": project_name,
            "routes_count": len(routes),
            "status": "ready",
            "message": f"Successfully onboarded {project_name} with {len(routes)} routes.",
        }


# Singleton onboarding service
onboarding_service = OnboardingService()

