"""Core Pydantic domain models for AuthLineage.

Provides strongly typed, validated models for releases, routes, sandboxes,
principals, and provenance tracking with credential masking and deterministic serialization.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from authlineage.core.enums import (
    AuthKind,
    NetworkMode,
    ParamRole,
    ReleaseRole,
    RouteSource,
    SandboxStatus,
)
from authlineage.core.exceptions import InvalidPrincipalError, InvalidReleaseError
from authlineage.core.hashing import sha256_json
from authlineage.core.validators import (
    normalize_http_method,
    normalize_path_template,
    validate_allowed_hosts,
    validate_commit_sha,
    validate_confidence,
    validate_port,
    validate_timezone_timestamp,
)


def _utcnow() -> str:
    """Returns current UTC ISO 8601 timestamp with explicit timezone offset (+00:00)."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Provenance(BaseModel):
    """Immutable audit trail and environment origin for artifacts and analysis runs."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    tool_commit: Optional[str] = None
    app_repo: Optional[str] = None
    app_commit: Optional[str] = None
    image_id: Optional[str] = None
    adapter: Optional[str] = None
    config_sha256: Optional[str] = None
    created_at: str = Field(default_factory=_utcnow)
    operator: Optional[str] = None

    @field_validator("tool_commit", "app_commit", mode="before")
    @classmethod
    def _validate_commits(cls, v: Optional[str]) -> Optional[str]:
        return validate_commit_sha(v)

    @field_validator("created_at")
    @classmethod
    def _validate_timestamp(cls, v: str) -> str:
        return validate_timezone_timestamp(v)

    def sha256(self) -> str:
        """Returns stable content address hash of the provenance block."""
        return sha256_json(self.model_dump(mode="json"))


class Release(BaseModel):
    """A built or inspected version of a target application."""
    model_config = ConfigDict(extra="ignore")

    app: str
    framework: str
    version: str
    tag: str
    role: ReleaseRole = ReleaseRole.VULNERABLE
    repo: str = ""
    image_tag: Optional[str] = None
    image_id: Optional[str] = None
    port: int = 5000
    health_path: str = "/health"
    run_env: Dict[str, str] = Field(default_factory=dict)
    provenance: Provenance = Field(default_factory=Provenance)

    @field_validator("app", "version", "tag")
    @classmethod
    def _validate_non_empty(cls, v: str, info) -> str:
        if not v or not isinstance(v, str) or not v.strip():
            raise InvalidReleaseError(f"Field '{info.field_name}' must be a non-empty string.")
        return v.strip()

    @field_validator("port")
    @classmethod
    def _validate_port(cls, v: int) -> int:
        return validate_port(v)

    @field_validator("role", mode="before")
    @classmethod
    def _validate_role(cls, v: Any) -> ReleaseRole:
        if isinstance(v, ReleaseRole):
            return v
        if isinstance(v, str):
            try:
                return ReleaseRole(v.lower().strip())
            except ValueError:
                valid_roles = [r.value for r in ReleaseRole]
                raise InvalidReleaseError(f"Invalid release role '{v}'. Must be one of {valid_roles}.")
        raise InvalidReleaseError(f"Invalid release role type: {type(v).__name__}")

    def sha256(self) -> str:
        """Computes content hash of this release metadata."""
        return sha256_json(self.model_dump(mode="json"))


class Sandbox(BaseModel):
    """An isolated execution environment for a specific application release."""
    model_config = ConfigDict(extra="ignore")

    sandbox_id: str = Field(default_factory=lambda: f"sbx-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}")
    release_id: Optional[str] = None
    container_name: Optional[str] = None
    release: Optional[Release] = None
    host: str = "127.0.0.1"
    port: int = 5000
    network_mode: NetworkMode = NetworkMode.INTERNAL
    allowed_hosts: List[str] = Field(default_factory=lambda: ["127.0.0.1", "localhost", "::1"])
    no_egress: bool = True
    container_id: Optional[str] = None
    ip: Optional[str] = None
    base_url: Optional[str] = None
    network: str = "al-sandbox"
    status: SandboxStatus = SandboxStatus.INITIALIZED
    created_at: str = Field(default_factory=_utcnow)

    @field_validator("port")
    @classmethod
    def _validate_port(cls, v: int) -> int:
        return validate_port(v)

    @field_validator("allowed_hosts")
    @classmethod
    def _validate_hosts(cls, v: List[str]) -> List[str]:
        return validate_allowed_hosts(v)

    @model_validator(mode="after")
    def _compute_urls_and_validate(self) -> Sandbox:
        if self.release and not self.release_id:
            self.release_id = f"{self.release.app}-{self.release.version}"
        if not self.base_url and self.host and self.port:
            self.base_url = f"http://{self.host}:{self.port}"
        return self


class Route(BaseModel):
    """An HTTP endpoint discovered from an application release."""
    model_config = ConfigDict(extra="ignore")

    method: str
    path_template: str
    handler: Optional[str] = None
    param_roles: Dict[str, Union[ParamRole, str]] = Field(default_factory=dict)
    source: RouteSource = RouteSource.INTROSPECTION
    confidence: float = 1.0
    raw: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("method", mode="before")
    @classmethod
    def _normalize_method(cls, v: str) -> str:
        return normalize_http_method(v)

    @field_validator("path_template", mode="before")
    @classmethod
    def _normalize_path(cls, v: str) -> str:
        return normalize_path_template(v)

    @field_validator("confidence")
    @classmethod
    def _validate_confidence(cls, v: float) -> float:
        return validate_confidence(v)

    def key(self) -> str:
        """Returns canonical method-path identity key, e.g. 'GET /api/docs/{id}'."""
        return f"{self.method.upper()} {self.path_template}"


class Principal(BaseModel):
    """An authenticated or anonymous identity used when probing application endpoints.
    
    Security Guarantee:
      Raw secret and token values are masked in `__repr__`, `__str__`, and `safe_dict()`
      to prevent accidental credential leakage in logs or reports.
    """
    model_config = ConfigDict(extra="ignore")

    label: str
    username: Optional[str] = None
    secret: Optional[str] = None
    auth_kind: AuthKind = AuthKind.NONE
    token: Optional[str] = None
    extra: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("label")
    @classmethod
    def _validate_label(cls, v: str) -> str:
        if not v or not isinstance(v, str) or not v.strip():
            raise InvalidPrincipalError("Principal label must be a non-empty string.")
        return v.strip()

    @field_validator("auth_kind", mode="before")
    @classmethod
    def _validate_auth_kind(cls, v: Any) -> AuthKind:
        if isinstance(v, AuthKind):
            return v
        if isinstance(v, str):
            try:
                return AuthKind(v.lower().strip())
            except ValueError:
                valid_kinds = [k.value for k in AuthKind]
                raise InvalidPrincipalError(f"Invalid auth_kind '{v}'. Must be one of {valid_kinds}.")
        raise InvalidPrincipalError(f"Invalid auth_kind type: {type(v).__name__}")

    def __repr__(self) -> str:
        masked_secret = "[REDACTED]" if self.secret else None
        masked_token = "[REDACTED]" if self.token else None
        return (
            f"Principal(label={self.label!r}, username={self.username!r}, "
            f"auth_kind={self.auth_kind.value!r}, secret={masked_secret!r}, token={masked_token!r})"
        )

    def __str__(self) -> str:
        return self.__repr__()

    def safe_dict(self) -> Dict[str, Any]:
        """Returns sanitized dictionary with secret values masked for display or audit."""
        d = self.model_dump(mode="json")
        if d.get("secret"):
            d["secret"] = "[REDACTED_SECRET]"
        if d.get("token"):
            d["token"] = "[REDACTED_TOKEN]"
        return d
