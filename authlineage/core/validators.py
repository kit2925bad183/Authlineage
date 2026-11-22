"""Pure validator functions for AuthLineage models.

Enforces strict structural constraints, URL path normalization, host safety,
and timezone validation.
"""
from __future__ import annotations

import ipaddress
import re
from datetime import datetime
from typing import List, Optional

from authlineage.core.exceptions import (
    InvalidPrincipalError,
    InvalidProvenanceError,
    InvalidReleaseError,
    InvalidRouteError,
    InvalidSandboxError,
)

# Git commit SHA (7 to 40 hex characters) or valid git ref (e.g. tag v1.0.0)
_COMMIT_RE = re.compile(r"^[0-9a-fA-F]{7,40}$|^v?[0-9A-Za-z][0-9A-Za-z._/-]*$")

# Permitted HTTP methods (including ANY for unconstrained framework patterns such as Django)
_VALID_METHODS = {"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS", "ANY"}

# Dangerous or metadata IP addresses that must never be permitted in allowed_hosts
_BLOCKED_HOST_PATTERNS = {
    "169.254.169.254",
    "metadata.google.internal",
    "100.100.100.200",
}


def validate_commit_sha(sha: Optional[str]) -> Optional[str]:
    """Validates that a commit SHA is a valid 7 to 40 char hex string."""
    if sha is None:
        return None
    cleaned = sha.strip()
    if not cleaned:
        return None
    if not _COMMIT_RE.match(cleaned):
        raise InvalidProvenanceError(f"Invalid commit SHA or git ref: '{sha}'. Must be 7-40 hex chars or valid git ref.")
    return cleaned.lower() if re.match(r"^[0-9a-fA-F]{7,40}$", cleaned) else cleaned


def validate_port(port: int) -> int:
    """Validates that a TCP port is in the valid user range (1 to 65535)."""
    if not isinstance(port, int) or port < 1 or port > 65535:
        raise InvalidReleaseError(f"Invalid port: {port}. Port must be an integer between 1 and 65535.")
    return port


def validate_confidence(confidence: float) -> float:
    """Validates that a route discovery confidence score is between 0.0 and 1.0."""
    try:
        conf = float(confidence)
    except (TypeError, ValueError):
        raise InvalidRouteError(f"Confidence must be a numeric value, got: {confidence}")
    if conf < 0.0 or conf > 1.0:
        raise InvalidRouteError(f"Confidence score must be between 0.0 and 1.0, got: {conf}")
    return conf


def normalize_http_method(method: str) -> str:
    """Normalizes and validates HTTP method names."""
    if not method or not isinstance(method, str):
        raise InvalidRouteError("HTTP method must be a non-empty string.")
    norm = method.strip().upper()
    if norm not in _VALID_METHODS:
        raise InvalidRouteError(f"Unsupported HTTP method: '{method}'. Valid: {_VALID_METHODS}")
    return norm


def normalize_path_template(path: str) -> str:
    """Normalizes URL path templates, converting framework converters to {param} notation.
    
    Examples:
        /api/docs/<int:id> -> /api/docs/{id}
        /api/docs/<id>     -> /api/docs/{id}
        /api/docs/{doc_id} -> /api/docs/{doc_id}
    """
    if not path or not isinstance(path, str):
        raise InvalidRouteError("Path template must be a non-empty string.")
    
    cleaned = path.strip()
    if not cleaned.startswith("/"):
        cleaned = "/" + cleaned
    
    # Replace Werkzeug/Flask <converter:param> and <param> with {param}
    cleaned = re.sub(r"<[a-zA-Z_][a-zA-Z0-9_]*:([a-zA-Z_][a-zA-Z0-9_]*)>", r"{\1}", cleaned)
    cleaned = re.sub(r"<([a-zA-Z_][a-zA-Z0-9_]*)>", r"{\1}", cleaned)
    
    # Remove redundant multiple slashes
    cleaned = re.sub(r"/+", "/", cleaned)
    
    # Remove trailing slash unless root
    if len(cleaned) > 1 and cleaned.endswith("/"):
        cleaned = cleaned[:-1]
        
    return cleaned


def validate_allowed_hosts(hosts: List[str]) -> List[str]:
    """Ensures sandbox allowed hosts do not contain public IPs or cloud metadata endpoints."""
    if not hosts:
        raise InvalidSandboxError("Sandbox allowed_hosts cannot be empty.")
    
    validated = []
    for host in hosts:
        h = host.strip().lower()
        if not h:
            continue
        if h in _BLOCKED_HOST_PATTERNS:
            raise InvalidSandboxError(f"Host '{h}' is explicitly forbidden (cloud metadata / link-local).")
        
        # Check if IP address
        try:
            ip = ipaddress.ip_address(h)
            if ip.is_global:
                raise InvalidSandboxError(
                    f"Public IP address '{h}' is forbidden in sandbox allowed_hosts. Must be private or loopback."
                )
        except ValueError:
            # Domain name: permit localhost or internal docker host names
            if h not in ("localhost", "internal", "host.docker.internal") and "." in h and not h.endswith(".local"):
                raise InvalidSandboxError(
                    f"External domain '{h}' is forbidden in sandbox allowed_hosts."
                )
        validated.append(h)
        
    if not validated:
        raise InvalidSandboxError("No valid hosts in sandbox allowed_hosts.")
    return validated


def validate_timezone_timestamp(ts: str) -> str:
    """Validates that an ISO 8601 timestamp includes timezone information."""
    if not ts or not isinstance(ts, str):
        raise InvalidProvenanceError("Timestamp must be a non-empty string.")
    
    # Ensure it ends with timezone specifier or offset
    # E.g. +00:00, -05:00, or Z
    try:
        # datetime.fromisoformat parses ISO 8601 in Python 3.11+
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            raise InvalidProvenanceError(f"Timestamp '{ts}' lacks timezone information. Must be timezone-aware.")
    except Exception as exc:
        raise InvalidProvenanceError(f"Malformed ISO 8601 timestamp: '{ts}' ({exc})")
    return ts
