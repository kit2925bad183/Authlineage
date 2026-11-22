"""AuthLineage Semantic Route Equivalence (SRE) Subsystem (Phase 5).

Exports:
  - match: Main SRE matching entrypoint
  - Models: Candidate, MappingResult, Decision, Outcome, HardConstraintEvidence, SoftScoreEvidence
  - Constraints: check_method_compatibility, check_resource_identity, check_effect_equality, check_transition_equality
  - Scoring: calculate_score, compute_schema_similarity, compute_column_similarity, validate_weights
  - Normalizer: instantiate_path, is_bulk_route, build_bulk_payload
  - Probing: probe_candidate_legitimate, RecordingExecutionTarget
  - Exceptions: SREError, UninstantiableRouteError, ResourceBindingError, LegitimateControlFailedError, InvalidWeightsError
"""
from authlineage.sre.constraints import (
    METHOD_CLASS,
    check_effect_equality,
    check_method_compatibility,
    check_resource_identity,
    check_transition_equality,
)
from authlineage.sre.exceptions import (
    ConstraintEvaluationError,
    InvalidWeightsError,
    LegitimateControlFailedError,
    ResourceBindingError,
    SREError,
    UninstantiableRouteError,
)
from authlineage.sre.models import (
    Candidate,
    Decision,
    HardConstraintEvidence,
    MappingResult,
    Outcome,
    SoftScoreEvidence,
)
from authlineage.sre.normalizer import (
    build_bulk_payload,
    extract_parameters,
    instantiate_path,
    is_bulk_route,
)
from authlineage.sre.probing import (
    RecordingExecutionTarget,
    probe_candidate_legitimate,
)
from authlineage.sre.scoring import (
    DEFAULT_THRESHOLD,
    DEFAULT_WEIGHTS,
    calculate_score,
    compute_column_similarity,
    compute_schema_similarity,
    validate_weights,
)
from authlineage.sre.sre import match

__all__ = [
    "match",
    "Candidate",
    "MappingResult",
    "Decision",
    "Outcome",
    "HardConstraintEvidence",
    "SoftScoreEvidence",
    "check_method_compatibility",
    "check_resource_identity",
    "check_effect_equality",
    "check_transition_equality",
    "METHOD_CLASS",
    "calculate_score",
    "compute_schema_similarity",
    "compute_column_similarity",
    "validate_weights",
    "DEFAULT_WEIGHTS",
    "DEFAULT_THRESHOLD",
    "instantiate_path",
    "is_bulk_route",
    "build_bulk_payload",
    "extract_parameters",
    "probe_candidate_legitimate",
    "RecordingExecutionTarget",
    "SREError",
    "UninstantiableRouteError",
    "ResourceBindingError",
    "LegitimateControlFailedError",
    "InvalidWeightsError",
    "ConstraintEvaluationError",
]

