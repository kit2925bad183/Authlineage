"""Exceptions for the Regression Localization subsystem (Phase 7 §2)."""
from __future__ import annotations


class LocalizationError(Exception):
    """Base exception for all regression localization errors."""


class InvalidSequenceError(LocalizationError):
    """Raised when release sequence is invalid, unordered, or empty."""


class ReferenceConditionError(LocalizationError):
    """Raised when initial fixed/vulnerable reference conditions are invalid or contradictory."""


class UnbuildableReleaseError(LocalizationError):
    """Raised when a mandatory reference release fails to build."""


class InsufficientObservationsError(LocalizationError):
    """Raised when insufficient oracle observations exist to establish localization."""


class OracleEvaluationError(LocalizationError):
    """Raised when the execution target or effect oracle encounters an unrecoverable failure."""

