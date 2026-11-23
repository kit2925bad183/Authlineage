"""Content address hashing for immutable records (Phase 7 §3.1)."""
from __future__ import annotations

import hashlib
import re
from typing import Any

from authlineage.storage.canonicalize import canonicalize_json

_HASH_REGEX = re.compile(r"^[0-9a-f]{64}$")


def compute_content_hash(record: Any, omit_transient: bool = True) -> str:
    """Computes a deterministic SHA-256 hex digest over canonical JSON bytes."""
    blob = canonicalize_json(record, omit_transient=omit_transient)
    return hashlib.sha256(blob).hexdigest()


def is_valid_content_hash(content_hash: str) -> bool:
    """Validates that a string is a valid 64-character lowercase SHA-256 hex string."""
    if not isinstance(content_hash, str):
        return False
    return bool(_HASH_REGEX.match(content_hash.strip().lower()))

