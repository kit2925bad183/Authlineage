"""Route normalization, parameter binding, and bulk endpoint recognition (Phase 5 §8, §9).

Provides:
  - Path parameter normalization for Flask and Django style templates:
    {id}, {did}, {document_id}, <id>, <did>, <int:pk>, etc.
  - Nested route parameter binding with parent context:
    /api/tenants/{tenant_id}/documents/{document_id}
  - Bulk endpoint recognition and request payload construction:
    POST /api/docs/export, POST /api/docs/batch, POST /api/docs/bulk
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

PARAM_REGEX = re.compile(r"\{([a-zA-Z0-9_]+)\}|<([a-zA-Z0-9_:]+)>")
BULK_REGEX = re.compile(r"bulk|batch|export", re.I)


def is_bulk_route(method: str, path: str) -> bool:
    """Identifies whether a route exhibits bulk/collection endpoint patterns."""
    return bool(BULK_REGEX.search(path)) and method.upper() in ("POST", "GET")


def build_bulk_payload(target_id: str, format_hint: str = "ids") -> Dict[str, Any]:
    """Constructs a legitimate bulk query payload for the target object ID."""
    if format_hint == "items":
        return {"items": [{"id": target_id}]}
    if format_hint == "doc_ids":
        return {"doc_ids": [target_id]}
    return {"ids": [target_id]}


def extract_parameters(path_template: str) -> List[str]:
    """Extracts parameter names from a path template."""
    params: List[str] = []
    for match in PARAM_REGEX.finditer(path_template):
        name = match.group(1) or match.group(2)
        if name:
            # Strip converter prefix like int:pk
            if ":" in name:
                name = name.split(":", 1)[1]
            params.append(name)
    return params


def instantiate_path(
    path_template: str,
    target_id: str,
    context: Optional[Dict[str, str]] = None,
) -> Tuple[Optional[str], Optional[str]]:
    """Binds target object and context parameters into a concrete URL path.
    
    Supports:
      1. Single parameter: {id}, {did}, {doc_id}, <did>, etc.
      2. Nested routes: /api/tenants/{tenant_id}/documents/{document_id}
    
    Returns:
      (concrete_path, bound_param_name) if successfully instantiated.
      (None, rejection_reason) if uninstantiable.
    """
    ctx = dict(context or {})

    # If target_id has a prefix like 't0-doc-active', infer parent tenant context 't0'
    if "tenant_id" not in ctx and "tenant" not in ctx:
        if target_id.startswith("t") and "-doc-" in target_id:
            ctx["tenant_id"] = target_id.split("-doc-")[0]
            ctx["tenant"] = ctx["tenant_id"]
        elif target_id.startswith("tenant-"):
            ctx["tenant_id"] = target_id.split("-")[1]
            ctx["tenant"] = ctx["tenant_id"]
        else:
            ctx["tenant_id"] = "t0"
            ctx["tenant"] = "t0"

    if "project_id" not in ctx:
        ctx["project_id"] = "proj-1"

    params = extract_parameters(path_template)

    # Route takes no path parameters
    if not params:
        return None, "no_path_parameters"

    # Single parameter route: bind target_id directly
    if len(params) == 1:
        param_name = params[0]
        # Replace {param_name} or <param_name> or <int:param_name>
        concrete = re.sub(r"\{" + re.escape(param_name) + r"\}", target_id, path_template)
        concrete = re.sub(r"<([a-zA-Z0-9_]*:)?\b" + re.escape(param_name) + r"\b>", target_id, concrete)
        return concrete, param_name

    # Nested route: multiple parameters
    # Identify the target resource parameter vs parent context parameters
    target_param: Optional[str] = None
    for p in reversed(params):  # Leaf parameter usually refers to the resource
        p_lower = p.lower()
        if any(term in p_lower for term in ("doc", "document", "file", "record", "item", "id", "pk")):
            target_param = p
            break

    if not target_param:
        target_param = params[-1]

    concrete = path_template
    for p in params:
        if p == target_param:
            val = target_id
        else:
            val = ctx.get(p) or ctx.get(f"{p}_id") or ctx.get(p.replace("_id", ""))
            if val is None:
                return None, f"missing_context_for_nested_parameter_{p}"

        concrete = re.sub(r"\{" + re.escape(p) + r"\}", str(val), concrete)
        concrete = re.sub(r"<([a-zA-Z0-9_]*:)?\b" + re.escape(p) + r"\b>", str(val), concrete)

    return concrete, target_param

