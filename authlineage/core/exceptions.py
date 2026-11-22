"""Core exceptions for AuthLineage models, validation, and serialization."""
from __future__ import annotations


class AuthLineageCoreError(Exception):
    """Base exception for all AuthLineage core model and domain errors."""


class InvalidReleaseError(AuthLineageCoreError):
    """Raised when release metadata fails validation."""


class ReleaseNotFoundError(AuthLineageCoreError):
    """Raised when a requested release cannot be located."""


class DuplicateReleaseError(AuthLineageCoreError):
    """Raised when attempting to register a release that already exists."""


class GitClassificationError(AuthLineageCoreError):
    """Raised when Git command execution fails during ancestor classification."""


class InvalidProvenanceError(AuthLineageCoreError):
    """Raised when provenance records contain invalid timestamps or commit SHAs."""


class InvalidSandboxError(AuthLineageCoreError):
    """Raised when sandbox host configuration violates security or network isolation boundaries."""


class HashingError(AuthLineageCoreError):
    """Raised when an object cannot be deterministically hashed."""


class InvalidRouteError(AuthLineageCoreError):
    """Raised when route templates or HTTP methods fail validation."""


class InvalidPrincipalError(AuthLineageCoreError):
    """Raised when principal configuration or credentials are invalid."""

