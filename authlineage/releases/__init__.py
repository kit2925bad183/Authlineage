"""AuthLineage Releases Package.

Provides release management, Git ancestry classification, and snapshot contracts.
"""
from authlineage.releases.exceptions import (
    BuildError,
    DuplicateReleaseError,
    GitClassificationError,
    InvalidReleaseError,
    ReleaseManagementError,
    ReleaseNotFoundError,
    SnapshotRestoreError,
)
from authlineage.releases.git_classifier import GitClassifier
from authlineage.releases.manager import (
    DockerSnapshotManager,
    InMemoryReleaseRepository,
    ReleaseError,
    ReleaseManager,
    ReleaseRepository,
    SnapshotManager,
    host_has_docker,
)
from authlineage.releases.validators import parse_semver_tuple, validate_chronological_releases

__all__ = [
    "BuildError",
    "DuplicateReleaseError",
    "GitClassificationError",
    "InvalidReleaseError",
    "ReleaseManagementError",
    "ReleaseNotFoundError",
    "SnapshotRestoreError",
    "GitClassifier",
    "DockerSnapshotManager",
    "InMemoryReleaseRepository",
    "ReleaseError",
    "ReleaseManager",
    "ReleaseRepository",
    "SnapshotManager",
    "host_has_docker",
    "parse_semver_tuple",
    "validate_chronological_releases",
]

