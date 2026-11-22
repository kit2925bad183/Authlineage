"""Core enumerations for the AuthLineage platform.

Defines standard types for release roles, authentication mechanisms, parameter roles,
route discovery sources, and classification outcomes.
"""
from __future__ import annotations

from enum import Enum


class ReleaseRole(str, Enum):
    """Role of a release in a vulnerability-to-regression analysis line."""
    VULNERABLE = "vulnerable"
    FIXED = "fixed"
    INTERMEDIATE = "intermediate"
    LATER = "later"


class AuthKind(str, Enum):
    """Authentication scheme used by a principal when probing endpoints."""
    NONE = "none"
    BASIC = "basic"
    COOKIE = "cookie"
    BEARER = "bearer"


class ParamRole(str, Enum):
    """Semantic role of a URL or body parameter."""
    OBJ_ID = "obj_id"
    PARENT_ID = "parent_id"
    TENANT_ID = "tenant_id"
    PAYLOAD = "payload"
    FILTER = "filter"
    PAGE = "page"
    UNKNOWN = "unknown"


class RouteSource(str, Enum):
    """Provenance mechanism through which a route was extracted."""
    INTROSPECTION = "introspection"
    OPENAPI = "openapi"
    CRAWL = "crawl"
    AST = "ast"


class ClassificationStatus(str, Enum):
    """Outcome of Git ancestry verification for release classification."""
    FIXED_VERIFIED = "FIXED_VERIFIED"
    FIX_NOT_PRESENT = "FIX_NOT_PRESENT"
    UNKNOWN = "UNKNOWN"
    CLASSIFICATION_ERROR = "CLASSIFICATION_ERROR"


class SandboxStatus(str, Enum):
    """Lifecycle state of an execution sandbox."""
    INITIALIZED = "initialized"
    STARTING = "starting"
    HEALTHY = "healthy"
    STOPPED = "stopped"
    FAILED = "failed"


class NetworkMode(str, Enum):
    """Network isolation mode for sandbox environments."""
    INTERNAL = "internal"
    NONE = "none"
    BRIDGE = "bridge"
    HOST = "host"

