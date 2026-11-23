"""AuthLineage Execution Subsystem.

Provides InProcessTarget, SandboxHttpTarget, assert_sandbox_host, SecurityConfig, and lifecycle helpers.
"""
from authlineage.execution.exceptions import (
    ConnectionExecutionError,
    DNSRebindingError,
    ExecutionError,
    MaxProbesExceededError,
    PayloadSizeExceededError,
    ProbeRateLimitError,
    RedirectSecurityError,
    StateRestorationError,
    TimeoutExecutionError,
    UnsafeTargetError,
)
from authlineage.execution.executor import (
    ExecutionTarget,
    InProcessTarget,
    Observation,
    RestorationResult,
    SandboxHttpTarget,
    assert_sandbox_host,
    execute_with_lifecycle,
    validate_redirect_target,
)
from authlineage.execution.safety import (
    DNSRebindingGuard,
    SecurityConfig,
    check_request_payload_size,
    redact_headers,
)

__all__ = [
    "ConnectionExecutionError",
    "DNSRebindingError",
    "ExecutionError",
    "MaxProbesExceededError",
    "PayloadSizeExceededError",
    "ProbeRateLimitError",
    "RedirectSecurityError",
    "StateRestorationError",
    "TimeoutExecutionError",
    "UnsafeTargetError",
    "ExecutionTarget",
    "InProcessTarget",
    "Observation",
    "RestorationResult",
    "SandboxHttpTarget",
    "SecurityConfig",
    "DNSRebindingGuard",
    "assert_sandbox_host",
    "check_request_payload_size",
    "execute_with_lifecycle",
    "redact_headers",
    "validate_redirect_target",
]
