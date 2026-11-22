"""Exceptions for Semantic Route Equivalence (SRE) subsystem (Phase 5)."""
from __future__ import annotations


class SREError(Exception):
    """Base exception for all SRE-related failures."""


class UninstantiableRouteError(SREError):
    """Raised when a candidate route has path parameters that cannot be bound."""


class ResourceBindingError(SREError):
    """Raised when the target resource cannot be bound to the candidate request."""


class LegitimateControlFailedError(SREError):
    """Raised when a legitimate control probe fails (e.g., application error or unexpected denial)."""


class InvalidWeightsError(SREError):
    """Raised when scoring weights are negative or fail normalization validation."""


class ConstraintEvaluationError(SREError):
    """Raised when a hard constraint cannot be evaluated due to insufficient data."""

