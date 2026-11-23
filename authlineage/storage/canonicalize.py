"""Canonical JSON serialization and normalization (Phase 7 §3.3).

Guarantees byte-identical output across platforms and runtimes:
  - Recursive sorted keys
  - Consistent Unicode handling (UTF-8, ensure_ascii=False)
  - Explicit null handling
  - Float precision stabilization
  - Redaction of authentication secrets and sensitive canary values
  - Omission of transient non-deterministic timestamps from hash payloads
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Set, Union
from pydantic import BaseModel

from authlineage.security.guard import sanitize_evidence_dict

# Fields that represent transient runtime metadata to omit from canonical content hash
TRANSIENT_METADATA_FIELDS: Set[str] = {
    "created_at",
    "updated_at",
    "timestamp",
    "execution_time_ms",
    "elapsed_seconds",
    "content_hash",  # Self-referential hash field
}


def canonicalize_value(val: Any, omit_transient: bool = True) -> Any:
    """Recursively normalizes Python values into canonical primitives."""
    if isinstance(val, BaseModel):
        val = val.model_dump()

    if isinstance(val, dict):
        cleaned: Dict[str, Any] = {}
        for k in sorted(val.keys()):
            if omit_transient and k in TRANSIENT_METADATA_FIELDS:
                continue
            cleaned[k] = canonicalize_value(val[k], omit_transient=omit_transient)
        return cleaned

    if isinstance(val, list):
        return [canonicalize_value(item, omit_transient=omit_transient) for item in val]

    if isinstance(val, tuple):
        return [canonicalize_value(item, omit_transient=omit_transient) for item in val]

    if isinstance(val, float):
        # Format floats consistently to prevent platform float representation divergence
        if val.is_integer():
            return int(val)
        return round(val, 8)

    if isinstance(val, str):
        # Normalize newlines across Windows and POSIX
        return val.replace("\r\n", "\n")

    return val


def canonicalize_json(record: Any, omit_transient: bool = True) -> bytes:
    """Serializes record to canonical byte-identical UTF-8 JSON bytes.
    
    1. Redacts secrets/passwords via sanitize_evidence_dict.
    2. Strips transient timestamps if omit_transient=True.
    3. Sorts keys recursively.
    4. Serializes with compact separators (',', ':') and ensure_ascii=False.
    """
    sanitized = sanitize_evidence_dict(record)
    canonical = canonicalize_value(sanitized, omit_transient=omit_transient)
    return json.dumps(
        canonical,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")

