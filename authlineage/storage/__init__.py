"""Storage and evidence persistence layer for AuthLineage (Phase 7 §3)."""
from __future__ import annotations

from authlineage.storage.canonicalize import canonicalize_json, canonicalize_value
from authlineage.storage.exceptions import (
    HashMismatchError,
    InvalidRecordError,
    PathTraversalError,
    RecordNotFoundError,
    SecretExposureError,
    StorageError,
)
from authlineage.storage.hashing import compute_content_hash, is_valid_content_hash
from authlineage.storage.provenance import (
    ProvenanceRecord,
    build_provenance,
    verify_parent_references,
)
from authlineage.storage.serialization import deserialize_record, serialize_record
from authlineage.storage.store import ContentAddressedStore, Store
from authlineage.storage.triage_store import (
    TriageStore,
    apply_migration_phase6,
    rollback_migration_phase6,
)

__all__ = [
    "ContentAddressedStore",
    "Store",
    "TriageStore",
    "apply_migration_phase6",
    "rollback_migration_phase6",
    "canonicalize_json",
    "canonicalize_value",
    "compute_content_hash",
    "is_valid_content_hash",
    "serialize_record",
    "deserialize_record",
    "ProvenanceRecord",
    "build_provenance",
    "verify_parent_references",
    "StorageError",
    "RecordNotFoundError",
    "HashMismatchError",
    "InvalidRecordError",
    "PathTraversalError",
    "SecretExposureError",
]

