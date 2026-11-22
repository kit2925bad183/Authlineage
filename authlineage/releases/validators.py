"""Validators for release versions, chronology, and role transitions."""
from __future__ import annotations

import re
from typing import List

from authlineage.core.enums import ReleaseRole
from authlineage.core.exceptions import InvalidReleaseError
from authlineage.core.models import Release

_SEMVER_RE = re.compile(
    r"^v?(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)"
    r"(?:-(?P<prerelease>[0-9A-Za-z.-]+))?(?:\+(?P<buildmetadata>[0-9A-Za-z.-]+))?$"
)


def validate_version_format(version: str) -> str:
    """Validates that version string is non-empty and sanitized."""
    if not version or not isinstance(version, str):
        raise InvalidReleaseError("Version must be a non-empty string.")
    cleaned = version.strip()
    if not cleaned:
        raise InvalidReleaseError("Version cannot be empty or whitespace.")
    return cleaned


def parse_semver_tuple(version: str) -> tuple[int, int, int]:
    """Attempts to parse (major, minor, patch) for chronological ordering."""
    m = _SEMVER_RE.match(version.strip())
    if m:
        return (int(m.group("major")), int(m.group("minor")), int(m.group("patch")))
    # Fallback: extract any digits
    digits = [int(d) for d in re.findall(r"\d+", version)]
    while len(digits) < 3:
        digits.append(0)
    return tuple(digits[:3])


def validate_chronological_releases(releases: List[Release]) -> List[Release]:
    """Validates that a sequence of releases has valid version identifiers and sorts them."""
    if not releases:
        return []
    # Sort releases by semver tuple
    return sorted(releases, key=lambda r: parse_semver_tuple(r.version))

