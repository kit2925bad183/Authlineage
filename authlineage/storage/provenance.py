"""Provenance tracking and parent evidence chaining (Phase 7 §3.2)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, ConfigDict, Field

from authlineage.storage.exceptions import InvalidRecordError


class ProvenanceRecord(BaseModel):
    """Immutable provenance envelope tracking origin, engine version, and parent links."""
    model_config = ConfigDict(extra="ignore")

    schema_version: str = "1.0.0"
    record_type: str
    content_hash: str
    project_id: Optional[str] = None
    release_id: Optional[str] = None
    source_commit: Optional[str] = None
    application_version: str = "1.0.0"
    adapter_version: str = "1.0.0"
    engine_version: str = "1.0.0"
    creation_timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))
    parent_evidence_references: List[str] = Field(default_factory=list)
    source_evidence_references: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


def build_provenance(
    record_type: str,
    content_hash: str,
    project_id: Optional[str] = None,
    release_id: Optional[str] = None,
    source_commit: Optional[str] = None,
    parent_evidence_references: Optional[List[str]] = None,
    source_evidence_references: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> ProvenanceRecord:
    """Builds a verified ProvenanceRecord envelope."""
    if not record_type:
        raise InvalidRecordError("Record type must be specified for provenance tracking.")
    if not content_hash:
        raise InvalidRecordError("Content hash must be provided.")

    return ProvenanceRecord(
        record_type=record_type,
        content_hash=content_hash,
        project_id=project_id,
        release_id=release_id,
        source_commit=source_commit,
        parent_evidence_references=parent_evidence_references or [],
        source_evidence_references=source_evidence_references or [],
        metadata=metadata or {},
    )


def verify_parent_references(
    record: Dict[str, Any],
    exists_fn: Any,
) -> bool:
    """Validates that all parent evidence references exist in the store."""
    provenance = record.get("provenance", {})
    parents = provenance.get("parent_evidence_references", [])
    for p_hash in parents:
        if not exists_fn(p_hash):
            return False
    return True

