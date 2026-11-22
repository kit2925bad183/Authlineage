"""Exceptions for the release management and Git classification subsystem."""
from __future__ import annotations

from authlineage.core.exceptions import (
    DuplicateReleaseError,
    GitClassificationError,
    InvalidReleaseError,
    ReleaseNotFoundError,
)


class ReleaseManagementError(Exception):
    """Base exception for release management errors."""


class SnapshotRestoreError(ReleaseManagementError):
    """Raised when application state snapshot or restore operations fail."""


class BuildError(ReleaseManagementError):
    """Raised when container image build fails."""


__all__ = [
    "ReleaseManagementError",
    "ReleaseNotFoundError",
    "DuplicateReleaseError",
    "InvalidReleaseError",
    "GitClassificationError",
    "SnapshotRestoreError",
    "BuildError",
]

