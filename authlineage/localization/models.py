"""Domain models for Regression Localization (Phase 7 §2).

Provides:
  - Strongly typed authorization states: ALLOWED, DENIED, INCONCLUSIVE, UNBUILDABLE, SKIPPED
  - Distinct transition classifications: FIX, REGRESSION, NO_CHANGE, UNKNOWN
  - Typed localization outcomes: LOCALIZED, AMBIGUOUS_RANGE, NO_REGRESSION_OBSERVED, INSUFFICIENT
  - Observation records and deterministic fingerprinting
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field

from authlineage.core.hashing import sha256_json

AuthorizationState = Literal["ALLOWED", "DENIED", "INCONCLUSIVE", "UNBUILDABLE", "SKIPPED"]
TransitionKind = Literal["FIX", "REGRESSION", "NO_CHANGE", "UNKNOWN"]
LocalizationOutcome = Literal["LOCALIZED", "AMBIGUOUS_RANGE", "NO_REGRESSION_OBSERVED", "INSUFFICIENT"]


class ReleaseObservation(BaseModel):
    """Observation recorded for a specific application release."""
    model_config = ConfigDict(extra="ignore")

    observation_id: str
    release_id: str
    state: AuthorizationState
    buildable: bool = True
    build_error: Optional[str] = None
    oracle_verdict: Optional[str] = None
    effect_category: Optional[str] = None
    status_code: Optional[int] = None
    probed_route: Optional[str] = None
    probed_method: Optional[str] = None
    evidence_hash: Optional[str] = None
    raw_evidence: Dict[str, Any] = Field(default_factory=dict)

    def is_allowed(self) -> bool:
        return self.state == "ALLOWED"

    def is_denied(self) -> bool:
        return self.state == "DENIED"


class LocalizationInput(BaseModel):
    """Input specification for the Regression Localization engine."""
    model_config = ConfigDict(extra="ignore")

    project_id: str
    ordered_release_ids: List[str]
    candidate_operation: Optional[str] = None
    route: Optional[str] = None
    method: Optional[str] = None
    reference_vulnerable_id: Optional[str] = None
    reference_fixed_id: Optional[str] = None
    observations: Dict[str, ReleaseObservation] = Field(default_factory=dict)
    strategy: str = "bisection"
    algorithm_version: str = "1.0.0"

    def compute_fingerprint(self) -> str:
        """Deterministic fingerprint computed over canonical input fields."""
        canonical = {
            "project_id": self.project_id,
            "ordered_release_ids": list(self.ordered_release_ids),
            "candidate_operation": self.candidate_operation or "",
            "route": self.route or "",
            "method": self.method or "",
            "reference_vulnerable_id": self.reference_vulnerable_id or "",
            "reference_fixed_id": self.reference_fixed_id or "",
            "strategy": self.strategy,
            "algorithm_version": self.algorithm_version,
        }
        return sha256_json(canonical)


class LocalizationResult(BaseModel):
    """Result of the Regression Localization engine with complete audit trace."""
    model_config = ConfigDict(extra="ignore")

    outcome: LocalizationOutcome
    first_affected_release: Optional[str] = None
    previous_unaffected_release: Optional[str] = None
    lower_bound: Optional[str] = None
    upper_bound: Optional[str] = None
    releases_evaluated: List[str] = Field(default_factory=list)
    releases_skipped: List[Dict[str, str]] = Field(default_factory=list)
    observation_ids: List[str] = Field(default_factory=list)
    reasoning_trace: List[str] = Field(default_factory=list)
    build_failures: List[str] = Field(default_factory=list)
    oracle_outcomes: Dict[str, str] = Field(default_factory=dict)
    input_fingerprint: str = ""
    result_fingerprint: str = ""
    algorithm_version: str = "1.0.0"

    def compute_result_fingerprint(self) -> str:
        """Deterministic fingerprint of the localization verdict and bounds."""
        canonical = {
            "outcome": self.outcome,
            "first_affected_release": self.first_affected_release or "",
            "previous_unaffected_release": self.previous_unaffected_release or "",
            "lower_bound": self.lower_bound or "",
            "upper_bound": self.upper_bound or "",
            "releases_evaluated": sorted(self.releases_evaluated),
            "build_failures": sorted(self.build_failures),
            "input_fingerprint": self.input_fingerprint,
            "algorithm_version": self.algorithm_version,
        }
        return sha256_json(canonical)

