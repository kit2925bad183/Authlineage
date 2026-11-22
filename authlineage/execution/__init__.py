"""AuthLineage Execution Subsystem.

Provides InProcessTarget, SandboxHttpTarget, assert_sandbox_host, and lifecycle helpers.
"""
from authlineage.execution.exceptions import (
    ConnectionExecutionError,
    ExecutionError,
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

__all__ = [
    "ConnectionExecutionError",
    "ExecutionError",
    "StateRestorationError",
    "TimeoutExecutionError",
    "UnsafeTargetError",
    "ExecutionTarget",
    "InProcessTarget",
    "Observation",
    "RestorationResult",
    "SandboxHttpTarget",
    "assert_sandbox_host",
    "execute_with_lifecycle",
    "validate_redirect_target",
]

