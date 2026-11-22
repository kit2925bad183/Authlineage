"""M5 — execution engine and state restoration lifecycle (Phase 4 §E2 C8, §D2 safety).

Exports InProcessTarget, SandboxHttpTarget, and assert_sandbox_host while guaranteeing
the mandatory SNAPSHOT -> PROBE -> DIFF -> RESTORE -> VERIFY transaction cycle.
"""
from __future__ import annotations

import time
from typing import Any, Callable, Dict, Optional, Tuple

from authlineage.core.models import Principal
from authlineage.execution.exceptions import (
    ConnectionExecutionError,
    ExecutionError,
    StateRestorationError,
    TimeoutExecutionError,
    UnsafeTargetError,
)
from authlineage.execution.safety import assert_sandbox_host, validate_redirect_target
from authlineage.execution.targets import (
    ExecutionTarget,
    InProcessTarget,
    Observation,
    RestorationResult,
    SandboxHttpTarget,
    _principal_headers,
)


def execute_with_lifecycle(
    target: ExecutionTarget,
    method: str,
    path: str,
    principal: Principal,
    body: Optional[Dict[str, Any]] = None,
    diff_fn: Optional[Callable[[Any, Any], Dict[str, Any]]] = None,
) -> Tuple[Observation, Optional[Dict[str, Any]], RestorationResult]:
    """Executes a probe under the mandatory non-contamination state restoration lifecycle:
    
      1. SNAPSHOT pre-probe state.
      2. EXECUTE probe.
      3. CAPTURE observation response.
      4. DIFF state (if diff function provided).
      5. RESTORE original clean state in a guaranteed finally block.
      6. VERIFY restoration success.
    """
    initial_snapshot = target.snapshot()
    observation: Optional[Observation] = None
    state_diff: Optional[Dict[str, Any]] = None
    restoration_res: Optional[RestorationResult] = None

    try:
        observation = target.send(method=method, path=path, principal=principal, body=body)
        if diff_fn and initial_snapshot is not None:
            post_snapshot = target.snapshot()
            state_diff = diff_fn(initial_snapshot, post_snapshot)
    finally:
        # Guaranteed restoration even when probe dispatch raises an exception
        if initial_snapshot is not None:
            restoration_res = target.restore(initial_snapshot)
            if not restoration_res.success:
                raise StateRestorationError(
                    f"State restoration failed after probe {method} {path}: {restoration_res.error}"
                )
        else:
            restoration_res = RestorationResult(success=True, duration_s=0.0)

    if observation is None:
        raise ExecutionError("Probe execution returned no observation.")

    return observation, state_diff, restoration_res


__all__ = [
    "UnsafeTargetError",
    "StateRestorationError",
    "ExecutionError",
    "ConnectionExecutionError",
    "TimeoutExecutionError",
    "Observation",
    "RestorationResult",
    "ExecutionTarget",
    "InProcessTarget",
    "SandboxHttpTarget",
    "assert_sandbox_host",
    "validate_redirect_target",
    "execute_with_lifecycle",
    "_principal_headers",
]
