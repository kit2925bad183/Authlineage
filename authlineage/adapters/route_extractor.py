"""Pure route normalization and extraction engine for Flask and Django.

Converts framework-specific URL routing rules into normalized AuthLineage Route domain models
without requiring a live web server or network calls.
"""
from __future__ import annotations

import re
from typing import Any, Iterable, List, Optional, Set, Tuple

from authlineage.core.enums import ParamRole, RouteSource
from authlineage.core.models import Route
from authlineage.core.validators import normalize_http_method, normalize_path_template

# Pattern matching Werkzeug parameter converters: <int:id>, <string:slug>, <path:file>, <id>
_WERKZEUG_PARAM_RE = re.compile(r"<(?:[^:<>]+:)?([^<>]+)>")

# Pattern matching Django 2+ path converters: <int:pk>, <slug:slug>, <str:name>, <uuid:uid>, <path:subpath>
_DJANGO_CONVERTER_RE = re.compile(r"<[a-zA-Z_][a-zA-Z0-9_]*:([a-zA-Z_][a-zA-Z0-9_]*)>")

# Pattern matching Django regex named capture groups: (?P<name>[^/]+) or (?P<id>\d+)
_DJANGO_REGEX_NAMED_RE = re.compile(r"\(\?P<([a-zA-Z_][a-zA-Z0-9_]*)>[^)]*\)")

# Known parameter role heuristics
_ROLE_HEURISTICS = {
    "id": ParamRole.OBJ_ID,
    "pk": ParamRole.OBJ_ID,
    "doc_id": ParamRole.OBJ_ID,
    "item_id": ParamRole.OBJ_ID,
    "experiment_id": ParamRole.OBJ_ID,
    "run_id": ParamRole.OBJ_ID,
    "model_id": ParamRole.OBJ_ID,
    "user_id": ParamRole.OBJ_ID,
    "page_id": ParamRole.OBJ_ID,
    "tenant_id": ParamRole.TENANT_ID,
    "org_id": ParamRole.TENANT_ID,
    "parent_id": ParamRole.PARENT_ID,
    "page": ParamRole.PAGE,
    "offset": ParamRole.PAGE,
    "limit": ParamRole.PAGE,
    "q": ParamRole.FILTER,
    "filter": ParamRole.FILTER,
    "query": ParamRole.FILTER,
}


def infer_param_roles(path_template: str) -> dict[str, ParamRole]:
    """Infers semantic roles for dynamic path parameters based on standard naming conventions."""
    params = re.findall(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}", path_template)
    roles: dict[str, ParamRole] = {}
    for p in params:
        p_lower = p.lower()
        if p_lower in _ROLE_HEURISTICS:
            roles[p] = _ROLE_HEURISTICS[p_lower]
        elif p_lower.endswith("_id") or p_lower.endswith("_pk"):
            roles[p] = ParamRole.OBJ_ID
        else:
            roles[p] = ParamRole.UNKNOWN
    return roles


def normalize_werkzeug_rule_path(rule_str: str) -> str:
    """Normalizes a Werkzeug rule string to canonical {param} template."""
    normalized = _WERKZEUG_PARAM_RE.sub(r"{\1}", rule_str)
    return normalize_path_template(normalized)


def normalize_django_pattern(raw_pattern: str) -> str:
    r"""Normalizes Django path pattern (converters or regex) to canonical {param} template.
    
    Examples:
        ^api/docs/(?P<id>\d+)/$ -> /api/docs/{id}/
        users/<int:pk>/         -> /users/{pk}/
        articles/<slug:slug>/   -> /articles/{slug}/
        sitemap\.xml$           -> /sitemap.xml
    """
    cleaned = raw_pattern.strip()
    
    # Replace regex named capture groups: (?P<name>...) -> {name}
    cleaned = _DJANGO_REGEX_NAMED_RE.sub(r"{\1}", cleaned)
    
    # Replace Django 2+ path converters: <int:pk> -> {pk}
    cleaned = _DJANGO_CONVERTER_RE.sub(r"{\1}", cleaned)
    
    # Remove regex anchors ^ and $
    cleaned = cleaned.lstrip("^").rstrip("$")
    
    # Unescape escaped periods
    cleaned = re.sub(r"\\([./])", r"\1", cleaned)
    
    # Ensure starting slash
    if not cleaned.startswith("/"):
        cleaned = "/" + cleaned
        
    return cleaned


def routes_from_werkzeug_map(rules: Iterable[Any]) -> list[Route]:
    """Pure extractor: converts Werkzeug/Flask URL map rules into normalized Route objects.
    
    Invariants:
      1. Drops auto-methods HEAD and OPTIONS as required by specification.
      2. Normalizes <converter:param> and <param> to {param}.
      3. Preserves multiple HTTP methods on the same endpoint path.
      4. Deduplicates identical (method, path_template) pairs.
      5. Infers parameter roles.
    """
    routes: list[Route] = []
    seen: Set[Tuple[str, str]] = set()

    for rule in rules:
        path_str = getattr(rule, "rule", None) or str(rule)
        path = normalize_werkzeug_rule_path(path_str)
        
        # Rule methods: strip HEAD and OPTIONS
        methods_raw = getattr(rule, "methods", None) or set()
        methods = sorted(m.upper() for m in methods_raw if m.upper() not in {"HEAD", "OPTIONS"})
        
        # If no methods specified, default to GET
        if not methods:
            methods = ["GET"]
            
        endpoint = getattr(rule, "endpoint", None)
        param_roles = infer_param_roles(path)

        for m in methods:
            key = (m, path)
            if key in seen:
                continue
            seen.add(key)
            routes.append(
                Route(
                    method=m,
                    path_template=path,
                    handler=str(endpoint) if endpoint else None,
                    param_roles=param_roles,
                    source=RouteSource.INTROSPECTION,
                    confidence=1.0,
                )
            )
            
    return routes


def walk_django_urlpatterns(patterns: Iterable[Any], prefix: str = "") -> list[Route]:
    """Recursively walks Django urlpatterns (including URLResolver and URLPattern objects)."""
    routes: list[Route] = []
    seen: Set[Tuple[str, str]] = set()

    for p in patterns:
        pattern_str = str(getattr(p, "pattern", p))
        full_pattern = prefix + pattern_str

        # If resolver with nested url_patterns (e.g. include())
        if hasattr(p, "url_patterns"):
            routes.extend(walk_django_urlpatterns(p.url_patterns, prefix=full_pattern))
        else:
            path = normalize_django_pattern(full_pattern)
            callback = getattr(p, "callback", None)
            handler = None
            if callback:
                mod = getattr(callback, "__module__", "")
                qualname = getattr(callback, "__qualname__", str(callback))
                handler = f"{mod}.{qualname}" if mod else qualname
                
            param_roles = infer_param_roles(path)
            
            # Django URL patterns don't constrain HTTP methods by default (method = "ANY" or standard verbs)
            # We record ANY for unconstrained Django views, or specific verbs if view defines them
            key = ("ANY", path)
            if key not in seen:
                seen.add(key)
                routes.append(
                    Route(
                        method="ANY",
                        path_template=path,
                        handler=handler,
                        param_roles=param_roles,
                        source=RouteSource.INTROSPECTION,
                        confidence=1.0,
                    )
                )

    return routes
