"""Deterministic cryptographic JSON hashing engine for AuthLineage.

Provides canonical SHA-256 hashing for evidence records, model snapshots,
and provenance data. Guarantees reproducible, order-independent digests.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

from pydantic import BaseModel

from authlineage.core.exceptions import HashingError


def _canonicalize(value: Any) -> Any:
    """Recursively validates and canonicalizes values for deterministic JSON serialization."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, BaseModel):
        return _canonicalize(value.model_dump(mode="json"))
    if isinstance(value, (list, tuple)):
        return [_canonicalize(item) for item in value]
    if isinstance(value, dict):
        # Sort keys deterministically
        return {str(k): _canonicalize(v) for k, v in sorted(value.items(), key=lambda pair: str(pair[0]))}
    
    # Reject non-deterministic or unsupported types explicitly
    raise HashingError(
        f"Unsupported data type for deterministic hashing: {type(value).__name__} (value: {value!r}). "
        "Sets, custom classes without JSON serialization, and complex objects are rejected to prevent non-reproducible digests."
    )


def sha256_json(data: Any) -> str:
    """Calculates a deterministic SHA-256 hexadecimal digest of JSON-compatible data.
    
    Ensures:
      - Dictionary key order independence (keys sorted lexicographically).
      - Strict UTF-8 Unicode encoding without ASCII escaping.
      - Standardized compact separators (',', ':') to eliminate whitespace variance.
      - Immediate failure (HashingError) on unsupported or non-deterministic data types.
    """
    try:
        canonical_obj = _canonicalize(data)
        encoded_bytes = json.dumps(
            canonical_obj,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
    except HashingError:
        raise
    except (TypeError, ValueError) as exc:
        raise HashingError(f"Failed to serialize object for hashing: {exc}") from exc

    return hashlib.sha256(encoded_bytes).hexdigest()

