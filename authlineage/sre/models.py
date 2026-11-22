"""Data models for Semantic Route Equivalence (SRE) subsystem (Phase 5).

Represents candidate evaluations, hard constraint evidence, soft evidence scoring,
and typed mapping outcomes:
  - MATCHED
  - MATCHED_WEAK
  - NOT_FOUND_VERIFIED
  - ABSTAIN
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional, Set

Decision = Literal["MATCH", "WEAK", "REJECT", "UNKNOWN"]
Outcome = Literal["MATCHED", "MATCHED_WEAK", "NOT_FOUND_VERIFIED", "ABSTAIN"]


@dataclass
class HardConstraintEvidence:
    """Detailed evaluation records for hard equivalence constraints."""
    e1_method: bool = False
    e2_identity: Optional[bool] = None  # None = uninstantiable / indeterminate -> UNKNOWN
    e5_effect: bool = False
    e6_transition: bool = False
    rejection_reasons: List[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return bool(self.e1_method and (self.e2_identity is True) and self.e5_effect and self.e6_transition)


@dataclass
class SoftScoreEvidence:
    """Detailed evaluation records for soft similarity scoring."""
    e4_schema: float = 0.0
    column_similarity: float = 0.0
    score: float = 0.0
    weights: Dict[str, float] = field(default_factory=dict)
    threshold: float = 0.5


@dataclass
class Candidate:
    """A candidate route evaluated for semantic equivalence against a protected operation."""
    method: str
    path: str
    e1_method: bool = False
    e2_identity: Optional[bool] = None  # None = cannot instantiate/bind -> UNKNOWN
    e5_effect: bool = False
    e6_transition_hard: bool = False
    e6_cols: float = 0.0
    e4_schema: float = 0.0
    score: float = 0.0
    hard: bool = False
    decision: Decision = "UNKNOWN"
    detail: str = ""
    observed_kind: Optional[str] = None
    observed_transition: Optional[str] = None
    observed_columns: List[str] = field(default_factory=list)
    disclosed_canary: bool = False
    schema_keys: Set[str] = field(default_factory=set)
    concrete_path: Optional[str] = None
    rejection_reasons: List[str] = field(default_factory=list)
    provenance: Optional[Dict[str, Any]] = None

    def key(self) -> str:
        return f"{self.method.upper()} {self.path}"


@dataclass
class MappingResult:
    """Typed outcome and evidence collection for an SRE matching run."""
    outcome: Outcome
    matched: List[Candidate] = field(default_factory=list)
    weak: List[Candidate] = field(default_factory=list)
    all_candidates: List[Candidate] = field(default_factory=list)
    reason: str = ""
    provenance: Optional[Dict[str, Any]] = None

    @property
    def has_match(self) -> bool:
        return self.outcome in ("MATCHED", "MATCHED_WEAK")

    @property
    def strong_match(self) -> Optional[Candidate]:
        return self.matched[0] if self.matched else None

