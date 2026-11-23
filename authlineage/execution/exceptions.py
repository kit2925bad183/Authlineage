"""Exceptions for the execution engine and sandbox safety subsystem."""
from __future__ import annotations


class ExecutionError(RuntimeError):
    """Base exception for all execution target and probe dispatch errors."""


class UnsafeTargetError(ExecutionError):
    """Raised when an HTTP probe destination violates sandbox allowlist or egress boundaries."""


class DNSRebindingError(UnsafeTargetError):
    """Raised when a resolved IP mutates or attempts DNS rebinding to an unauthorized address."""


class RedirectSecurityError(UnsafeTargetError):
    """Raised when an HTTP redirect violates sandbox security policies or hop limits."""


class StateRestorationError(ExecutionError):
    """Raised when application state snapshot or restoration fails or leaves dirty state."""


class ConnectionExecutionError(ExecutionError):
    """Raised when an HTTP connection to a sandboxed target fails."""


class TimeoutExecutionError(ExecutionError):
    """Raised when an execution probe exceeds its configured timeout budget."""


class ProbeRateLimitError(ExecutionError):
    """Raised when probes exceed configured rate limits."""


class PayloadSizeExceededError(ExecutionError):
    """Raised when request body or response content exceeds sandbox safety thresholds."""


class MaxProbesExceededError(ExecutionError):
    """Raised when probe dispatch exceeds the total configured probe budget."""
