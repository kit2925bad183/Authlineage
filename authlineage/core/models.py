"""Core data models for AuthLineage (Phase 4 §E4 data model, Stage 2 subset).

Only the structures the Stage 2 components (release manager, adapters) actually produce are defined
here. Later stages add Witness, RouteCorrespondence, OracleResult, ClassificationResult, etc.
Every record carries a ``provenance`` block so results are traceable (Phase 4 §E6).
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Provenance(BaseModel):
    """Where a record came from. Attached to every stored record (Phase 4 §E4)."""

    tool_commit: Optional[str] = None          # authlineage git sha
    app_repo: Optional[str] = None
    app_commit: Optional[str] = None
    image_id: Optional[str] = None             # docker image digest
    adapter: Optional[str] = None              # e.g. "flask-mlflow@0.1"
    config_sha256: Optional[str] = None
    created_at: str = Field(default_factory=_utcnow)
    operator: Optional[str] = None


class Release(BaseModel):
    """One built, runnable release of an application."""

    app: str
    framework: str
    version: str
    tag: str
    role: Literal["vulnerable", "fixed", "later", "intermediate"]
    repo: str
    image_tag: str                             # local docker tag, e.g. authlineage/mlflow:3.10.1
    image_id: Optional[str] = None
    port: int
    health_path: str
    run_env: dict[str, str] = Field(default_factory=dict)
    provenance: Provenance = Field(default_factory=Provenance)


class Sandbox(BaseModel):
    """A running container for one release, reachable only on the internal network."""

    container_name: str
    release: Release
    ip: str
    base_url: str                              # http://<ip>:<port>
    network: str
    started_at: str = Field(default_factory=_utcnow)


ParamRole = Literal["obj_id", "parent_id", "tenant_id", "payload", "filter", "page", "unknown"]


class Route(BaseModel):
    """One HTTP route discovered from an application release (Phase 4 §E4)."""

    method: str
    path_template: str                         # normalised, e.g. /api/2.0/mlflow/experiments/get
    handler: Optional[str] = None              # fully-qualified handler symbol if known
    param_roles: dict[str, ParamRole] = Field(default_factory=dict)
    source: Literal["introspection", "openapi", "crawl"] = "introspection"
    confidence: float = 1.0
    raw: dict = Field(default_factory=dict)    # adapter-specific extras

    def key(self) -> str:
        return f"{self.method.upper()} {self.path_template}"


class Principal(BaseModel):
    """An authenticated (or anonymous) actor used when probing a release."""

    label: str                                 # owner, same-tenant, other-tenant, admin, anonymous, ...
    username: Optional[str] = None
    secret: Optional[str] = None               # test-only credential, never a real one
    auth_kind: Literal["none", "basic", "cookie", "bearer"] = "none"
    token: Optional[str] = None
    extra: dict = Field(default_factory=dict)


def sha256_json(obj: object) -> str:
    """Stable content hash of a JSON-serialisable object (sorted keys, excludes nothing)."""
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()
