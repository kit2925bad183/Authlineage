"""M6 — Policy Evolution Triage (PET) Engine (Phase 6).

Deterministic, rule-based classification over typed evidence:
  1. INSUFFICIENT
  2. NO_RELAXATION
  3. REGRESSION
  4. INTENDED
  5. UNCERTAIN

Integrates with both the new strongly-typed Pydantic contract (triage_policy_change)
and legacy benchmark harnesses (classify, Evidence).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union

from authlineage.triage.evidence import (
    deduplicate_evidence,
    legacy_evidence_to_items,
)
from authlineage.triage.exceptions import InvalidInputError, TriageError
from authlineage.triage.explanations import build_explanations
from authlineage.triage.models import (
    EvidenceItem,
    TriageInput,
    TriageOutcome,
    TriageResult,
)
from authlineage.triage.rules import evaluate_ordered_rules


@dataclass
class Evidence:
    """Legacy Evidence pack for backwards-compatibility with benchmark runners."""
    mapping_outcome: str
    observation_stable: bool = True
    legit_control_ok: bool = True
    relaxed: bool = False
    fix_hunk_removed: bool = False
    relaxation_localized: bool = False
    commit_msg_intent: bool = False
    release_note_intent: bool = False
    changelog_intent: bool = False
    test_asserts_new_access: bool = False
    later_fix_restored: bool = False


def _to_triage_input(data: Union[TriageInput, Evidence, Dict[str, Any]], mode: str = "default") -> TriageInput:
    """Normalizes any supported input format into a validated TriageInput model."""
    if isinstance(data, TriageInput):
        return data

    if isinstance(data, Evidence):
        items = legacy_evidence_to_items(data)
        return TriageInput(
            mapping_outcome=data.mapping_outcome,
            relaxed=data.relaxed,
            legit_control_ok=data.legit_control_ok,
            observation_stable=data.observation_stable,
            evidence_items=items,
            mode=mode,
        )

    if isinstance(data, dict):
        # Extract evidence items if already given as a list of dicts
        ev_items: List[EvidenceItem] = []
        if "evidence_items" in data:
            for item in data["evidence_items"]:
                if isinstance(item, EvidenceItem):
                    ev_items.append(item)
                elif isinstance(item, dict):
                    ev_items.append(EvidenceItem(**item))
        else:
            # Check for boolean flags
            ev_items = legacy_evidence_to_items(data)

        return TriageInput(
            mapping_outcome=data.get("mapping_outcome", "MATCHED"),
            relaxed=data.get("relaxed", False),
            legit_control_ok=data.get("legit_control_ok", True),
            observation_stable=data.get("observation_stable", True),
            evidence_items=ev_items,
            mode=data.get("mode", mode),
            finding_id=data.get("finding_id"),
            project_id=data.get("project_id"),
            release_id=data.get("release_id"),
            route=data.get("route"),
            operation=data.get("operation"),
        )

    raise ValueError(f"Unsupported input type for triage: {type(data).__name__}")


def triage_policy_change(
    input_data: Union[TriageInput, Evidence, Dict[str, Any]],
    mode: Optional[str] = None,
) -> TriageResult:
    """Deterministic, rule-based triage over typed evidence.
    
    Produces an explainable and reproducible classification across:
      - INSUFFICIENT
      - NO_RELAXATION
      - REGRESSION
      - INTENDED
      - UNCERTAIN
    """
    selected_mode = mode or "default"
    inp = _to_triage_input(input_data, mode=selected_mode)

    # 1. Deterministic Input Fingerprint
    input_fp = inp.compute_fingerprint()

    # 2. Ordered Rule Evaluation
    outcome, rule_id, supporting, contradicting, missing, reason = evaluate_ordered_rules(inp)

    # 3. Explanations
    human_exp, machine_exp = build_explanations(
        outcome=outcome,
        rule_id=rule_id,
        supporting_items=supporting,
        contradicting_items=contradicting,
        missing_items=missing,
        triage_mode=inp.mode,
        context_details={"reason": reason},
    )

    # 4. Evidence list for backwards-compatibility
    legacy_ev: List[Dict[str, Any]] = []
    for item in supporting:
        legacy_ev.append({
            "id": item.evidence_id,
            "polarity": item.polarity,
            "strength": item.strength,
            "type": item.evidence_type,
        })

    low_confidence = inp.mapping_outcome == "MATCHED_WEAK"

    result = TriageResult(
        outcome=outcome,
        rule_id=rule_id,
        human_explanation=human_exp,
        machine_explanation=machine_exp,
        supporting_evidence_ids=[e.evidence_id for e in supporting],
        contradicting_evidence_ids=[e.evidence_id for e in contradicting],
        missing_evidence=missing,
        mapping_status=inp.mapping_outcome,
        relaxation_status=inp.relaxed,
        triage_mode=inp.mode,
        engine_version="1.0.0",
        input_fingerprint=input_fp,
        evidence=legacy_ev,
        low_confidence=low_confidence,
    )

    # 5. Deterministic Result Fingerprint
    result.result_fingerprint = result.compute_result_fingerprint()

    return result


LEGACY_RULE_ID_MAP = {
    "R1_sre_abstain": "R0a",
    "R1_not_found": "R0b",
    "R1_unstable_observation": "R0c",
    "R1_control_failed": "R0d",
    "R2_no_relaxation": "R0e",
    "R5_contradiction": "R1",
    "R3_anti_intent": "R2",
    "R4_corroborated_intent": "R3",
    "R5_commit_only": "R4",
    "R5_test_only": "R4",
    "R5_doc_only": "R4",
    "R5_strict_doc_only": "R4s",
    "R5_lenient_presumption": "R5l",
    "R5_no_evidence": "R5",
}


def classify(e: Evidence, strictness: str = "default") -> TriageResult:
    """Backwards-compatible interface for legacy benchmark runners."""
    res = triage_policy_change(e, mode=strictness)
    legacy_rule_id = LEGACY_RULE_ID_MAP.get(res.rule_id, res.rule_id)
    return res.model_copy(update={"rule_id": legacy_rule_id})
