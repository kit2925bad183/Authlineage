"""Canonical serialization and deserialization routines (Phase 7 §3.3)."""
from __future__ import annotations

import json
from typing import Any, Dict

from authlineage.storage.canonicalize import canonicalize_json
from authlineage.storage.exceptions import InvalidRecordError


def serialize_record(record: Dict[str, Any], omit_transient: bool = False) -> bytes:
    """Serializes a record dictionary into canonical UTF-8 JSON bytes."""
    if not isinstance(record, dict):
        raise InvalidRecordError("Only dictionary records can be serialized.")
    return canonicalize_json(record, omit_transient=omit_transient)


def deserialize_record(blob: bytes | str) -> Dict[str, Any]:
    """Deserializes JSON bytes or string into a Python dictionary."""
    if isinstance(blob, str):
        blob = blob.encode("utf-8")
    try:
        data = json.loads(blob.decode("utf-8"))
        if not isinstance(data, dict):
            raise InvalidRecordError("Serialized payload must be a JSON object.")
        return data
    except Exception as exc:
        raise InvalidRecordError(f"Malformed JSON payload: {exc}") from exc

