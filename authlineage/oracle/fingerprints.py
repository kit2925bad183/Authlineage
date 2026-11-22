"""Authorization denial and application error signature fingerprints."""
from __future__ import annotations

from typing import List, Optional

# Standard HTTP authorization denial response fingerprints
DEFAULT_DENY_FINGERPRINTS: List[str] = [
    "forbidden",
    "permission denied",
    "not allowed",
    "unauthorized",
    "access denied",
    "insufficient privilege",
    "403 forbidden",
    "user does not have permission",
    "action not permitted",
]

# Standard application failure fingerprints
DEFAULT_ERROR_FINGERPRINTS: List[str] = [
    "internal server error",
    "traceback (most recent call last)",
    "uncaught exception",
    "500 internal server error",
]


def matches_denial_fingerprint(body_text: str, custom_fingerprints: Optional[List[str]] = None) -> bool:
    """True iff body contains an authorization-denial keyword or phrase."""
    if not body_text:
        return False
    lower = body_text.lower()
    fps = custom_fingerprints or DEFAULT_DENY_FINGERPRINTS
    return any(fp in lower for fp in fps)


def matches_error_fingerprint(body_text: str, custom_fingerprints: Optional[List[str]] = None) -> bool:
    """True iff body contains an unhandled application failure fingerprint."""
    if not body_text:
        return False
    lower = body_text.lower()
    fps = custom_fingerprints or DEFAULT_ERROR_FINGERPRINTS
    return any(fp in lower for fp in fps)

