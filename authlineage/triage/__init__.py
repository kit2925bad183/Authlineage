"""AuthLineage Policy Evolution Triage (PET) Subsystem (Phase 6).

Exports:
  - triage_policy_change: Main deterministic triage entrypoint
  - classify: Backwards-compatible legacy classification function
  - Models: TriageInput, TriageResult, EvidenceItem, Evidence, TriageOutcome
  - Rules: evaluate_ordered_rules
  - Modes: get_mode_policy, MODE_POLICIES
  - Evidence: deduplicate_evidence, count_independent_doc_sources, group_evidence
  - Explanations: build_explanations
  - Exceptions: TriageError, InvalidEvidenceError, InvalidModeError, MissingInputError, EvaluationError
"""
from authlineage.triage.evidence import (
    count_independent_doc_sources,
    deduplicate_evidence,
    group_evidence,
    legacy_evidence_to_items,
)
from authlineage.triage.exceptions import (
    EvaluationError,
    InvalidEvidenceError,
    InvalidModeError,
    MissingInputError,
    TriageError,
)
from authlineage.triage.explanations import build_explanations
from authlineage.triage.models import (
    EvidenceItem,
    TriageInput,
    TriageOutcome,
    TriageResult,
)
from authlineage.triage.modes import MODE_POLICIES, get_mode_policy
from authlineage.triage.rules import evaluate_ordered_rules
from authlineage.triage.triage import Evidence, classify, triage_policy_change

__all__ = [
    "triage_policy_change",
    "classify",
    "Evidence",
    "TriageInput",
    "TriageResult",
    "EvidenceItem",
    "TriageOutcome",
    "evaluate_ordered_rules",
    "get_mode_policy",
    "MODE_POLICIES",
    "deduplicate_evidence",
    "count_independent_doc_sources",
    "group_evidence",
    "legacy_evidence_to_items",
    "build_explanations",
    "TriageError",
    "InvalidEvidenceError",
    "InvalidModeError",
    "MissingInputError",
    "EvaluationError",
]
