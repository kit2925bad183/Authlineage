"""Pydantic domain models for Policy Evolution Triage (Phase 6 §3.1–§3.5).

Defines:
  - Exact outcome types: INSUFFICIENT, NO_RELAXATION, REGRESSION, INTENDED, UNCERTAIN
  - Structured evidence models with provenance and content hashing
  - Normalized triage input contract
  - Deterministic triage result representation
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, Set
from pydantic import BaseModel, ConfigDict, Field, field_validator

from authlineage.core.hashing import sha256_json

TriageOutcome = Literal["INSUFFICIENT", "NO_RELAXATION", "REGRESSION", "INTENDED", "UNCERTAIN"]
EvidencePolarity = Literal["anti_intent", "intent", "neutral"]
EvidenceStrength = Literal["weak", "medium", "strong"]

ANTI_INTENT_TYPES: Set[str] = {
    "fix_hunk_removed",
    "relaxation_localized",
    "later_fix_restored",
}

INTENT_TYPES: Set[str] = {
    "release_note",
    "changelog",
    "commit_msg",
    "test_asserts_new_access",
}


class EvidenceItem(BaseModel):
    """Structured evidence item supporting provenance, source tracing, and content hashing."""
    model_config = ConfigDict(extra="ignore")

    evidence_id: str
    evidence_type: str
    source_file: Optional[str] = None
    source_commit: Optional[str] = None
    line_range: Optional[str] = None
    release_id: Optional[str] = None
    description: str = ""
    confidence: float = 1.0
    verified: bool = True
    content_hash: Optional[str] = None
    provenance: Dict[str, Any] = Field(default_factory=dict)

    @property
    def polarity(self) -> EvidencePolarity:
        if self.evidence_type in ANTI_INTENT_TYPES:
            return "anti_intent"
        if self.evidence_type in INTENT_TYPES:
            return "intent"
        return "neutral"

    @property
    def strength(self) -> EvidenceStrength:
        if self.evidence_type in ("test_asserts_new_access", "fix_hunk_removed", "relaxation_localized", "later_fix_restored"):
            return "strong"
        if self.evidence_type in ("release_note", "changelog"):
            return "medium"
        return "weak"

    def compute_content_hash(self) -> str:
        """Deterministic content address hash over canonical evidence fields."""
        payload = {
            "evidence_type": self.evidence_type,
            "source_file": self.source_file or "",
            "source_commit": self.source_commit or "",
            "line_range": self.line_range or "",
            "description": self.description,
            "verified": self.verified,
        }
        return sha256_json(payload)


class TriageInput(BaseModel):
    """Input contract for the Policy Evolution Triage engine."""
    model_config = ConfigDict(extra="ignore")

    mapping_outcome: str  # MATCHED, MATCHED_WEAK, NOT_FOUND_VERIFIED, ABSTAIN
    relaxed: bool = False
    legit_control_ok: bool = True
    observation_stable: bool = True
    evidence_items: List[EvidenceItem] = Field(default_factory=list)
    mode: str = "default"
    finding_id: Optional[str] = None
    project_id: Optional[str] = None
    release_id: Optional[str] = None
    route: Optional[str] = None
    operation: Optional[str] = None

    @field_validator("mode")
    @classmethod
    def _validate_mode(cls, v: str) -> str:
        m = v.lower().strip()
        if m not in ("default", "strict", "lenient"):
            raise ValueError(f"Invalid triage mode '{v}'. Must be one of: default, strict, lenient.")
        return m

    def compute_fingerprint(self) -> str:
        """Deterministic fingerprint over normalized analysis inputs (NO timestamps or random IDs)."""
        sorted_ev = sorted(
            [e.content_hash or e.compute_content_hash() for e in self.evidence_items]
        )
        canonical = {
            "mapping_outcome": self.mapping_outcome,
            "relaxed": self.relaxed,
            "legit_control_ok": self.legit_control_ok,
            "observation_stable": self.observation_stable,
            "mode": self.mode,
            "evidence_hashes": sorted_ev,
            "route": self.route or "",
            "operation": self.operation or "",
        }
        return sha256_json(canonical)


class TriageResult(BaseModel):
    """Deterministic Policy Evolution Triage outcome and audit trace."""
    model_config = ConfigDict(extra="ignore")

    outcome: TriageOutcome
    rule_id: str
    human_explanation: str
    machine_explanation: Dict[str, Any] = Field(default_factory=dict)
    supporting_evidence_ids: List[str] = Field(default_factory=list)
    contradicting_evidence_ids: List[str] = Field(default_factory=list)
    missing_evidence: List[str] = Field(default_factory=list)
    mapping_status: str
    relaxation_status: bool
    triage_mode: str = "default"
    engine_version: str = "1.0.0"
    input_fingerprint: str
    result_fingerprint: str = ""
    evidence: List[Dict[str, Any]] = Field(default_factory=list)
    low_confidence: bool = False

    @property
    def label(self) -> str:
        """Backwards-compatible alias for existing benchmark pipeline callers."""
        if self.mapping_status == "NOT_FOUND_VERIFIED":
            return "OPERATION_NOT_FOUND"
        return self.outcome

    @property
    def explanation(self) -> str:
        """Backwards-compatible alias for human explanation text."""
        return self.human_explanation

    def compute_result_fingerprint(self) -> str:
        """Deterministic fingerprint of the triage verdict (NO timestamps)."""
        canonical = {
            "outcome": self.outcome,
            "rule_id": self.rule_id,
            "supporting_evidence_ids": sorted(self.supporting_evidence_ids),
            "contradicting_evidence_ids": sorted(self.contradicting_evidence_ids),
            "triage_mode": self.triage_mode,
            "input_fingerprint": self.input_fingerprint,
            "engine_version": self.engine_version,
        }
        return sha256_json(canonical)
