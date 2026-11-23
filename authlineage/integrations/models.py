"""Typed models and schemas for Phase 9 real-world application integrations."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


@dataclass
class ContainerMetadata:
    """Metadata regarding Docker container configuration and isolation posture."""
    image_tag: str
    image_id: Optional[str] = None
    status: str = "NOT_RUNNING"  # RUNNING, STOPPED, BLOCKED_BY_ENVIRONMENT
    network_mode: str = "sandbox_net (internal)"
    egress_blocked: bool = True
    unprivileged_user: bool = True
    capabilities_dropped: List[str] = field(default_factory=lambda: ["ALL"])
    read_only_root: bool = False


@dataclass
class PrincipalMetadata:
    """Sanitized test principal descriptor with credentials omitted."""
    label: str
    username: str
    role: str
    tenant_id: Optional[str] = None
    auth_kind: str = "NONE"


@dataclass
class RouteObservation:
    """Observed application route from framework adapter introspection."""
    method: str
    path_template: str
    handler: str
    auth_required: bool = False
    permission_level: str = "PUBLIC"  # PUBLIC, AUTHENTICATED, TENANT_ISOLATED, ADMIN


@dataclass
class EffectObservation:
    """Empirical effect classified by the oracle during live probing."""
    probe_method: str
    probe_path: str
    principal_label: str
    http_status: int
    effect_category: str  # AUTHN_FAIL, APP_ERROR, ALLOWED_EFFECT, AUTHZ_DENY, INCONCLUSIVE
    canary_disclosed: bool = False
    db_mutated: bool = False
    duration_ms: float = 0.0
    error: Optional[str] = None


@dataclass
class IntegrationTestCase:
    """Individual integration test case verifying an authorization policy or boundary."""
    test_id: str
    name: str
    description: str
    target_route: str
    principal_label: str
    expected_vuln_effect: str
    expected_fixed_effect: str
    actual_vuln_effect: Optional[str] = None
    actual_fixed_effect: Optional[str] = None
    status: str = "PENDING"  # PASSED, FAILED, BLOCKED_BY_ENVIRONMENT, SKIPPED
    evidence_hash: Optional[str] = None


@dataclass
class IntegrationEnvironment:
    """Host or container execution environment descriptor."""
    name: str  # flask, django, mlflow, wagtail
    environment_type: str  # in_process, live_http, docker
    base_url: str
    db_backend: str  # sqlite, postgresql
    container: Optional[ContainerMetadata] = None
    status: str = "INITIALIZED"


@dataclass
class IntegrationFailure:
    """Failure record for an integration test."""
    test_id: str
    failure_type: str
    message: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class IntegrationSummary:
    """Consolidated report for a framework or application integration suite."""
    integration_id: str
    app_name: str
    framework: str
    app_version_vuln: str
    app_version_fixed: str
    status: str  # INTEGRATION_TESTED, END_TO_END_TESTED, PARTIALLY_SUPPORTED, BLOCKED_BY_ENVIRONMENT, FAILED
    execution_mode: str  # live_http, in_process, docker
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    blocked_tests: int = 0
    skipped_tests: int = 0
    supported_features: List[str] = field(default_factory=list)
    unsupported_features: List[str] = field(default_factory=list)
    limitations: List[str] = field(default_factory=list)
    evidence_hashes: List[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

