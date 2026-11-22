"""Exceptions for Policy Evolution Triage (PET) subsystem (Phase 6)."""
from __future__ import annotations


class TriageError(Exception):
    """Base exception for all triage engine errors."""


class InvalidEvidenceError(TriageError):
    """Raised when an evidence item is malformed or invalid."""


class InvalidModeError(TriageError):
    """Raised when an unsupported triage mode is requested."""


class MissingInputError(TriageError):
    """Raised when required triage input fields are missing."""


InvalidInputError = MissingInputError


class EvaluationError(TriageError):
    """Raised when an unexpected error occurs during rule evaluation."""
