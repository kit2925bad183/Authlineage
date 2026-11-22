"""Human- and machine-readable explanation generator for triage decisions (Phase 6 §3.5)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from authlineage.triage.models import EvidenceItem, TriageOutcome


def build_explanations(
    outcome: TriageOutcome,
    rule_id: str,
    supporting_items: List[EvidenceItem],
    contradicting_items: List[EvidenceItem],
    missing_items: List[str],
    triage_mode: str,
    context_details: Optional[Dict[str, Any]] = None,
) -> tuple[str, Dict[str, Any]]:
    """Generates both human-readable narrative and structured machine-readable explanation."""
    ctx = context_details or {}

    # 1. Human-Readable Explanation
    if outcome == "INSUFFICIENT":
        human = f"Analysis is inconclusive ({rule_id}): {ctx.get('reason', 'Required mapping or execution evidence could not be verified')}."
    elif outcome == "NO_RELAXATION":
        human = "No authorization relaxation was observed. All protected operations remain strictly enforced across authorized boundaries."
    elif outcome == "REGRESSION":
        sup_names = [e.evidence_type for e in supporting_items]
        human = (
            f"Accidental authorization regression detected ({rule_id}). "
            f"Supported by strong anti-intent evidence ({', '.join(sup_names) if sup_names else 'unexplained permission expansion'}) "
            f"with no credible intent documentation or tests."
        )
    elif outcome == "INTENDED":
        human = (
            f"Intentional policy change verified ({rule_id}). "
            "Corroborated by executable test assertions covering the newly permitted access and official documentation/release notes."
        )
    elif outcome == "UNCERTAIN":
        if contradicting_items:
            human = (
                f"Triage outcome is uncertain ({rule_id}) due to direct contradictions between anti-intent evidence "
                f"({[e.evidence_type for e in contradicting_items]}) and intent evidence ({[e.evidence_type for e in supporting_items]})."
            )
        else:
            human = (
                f"Triage outcome is uncertain ({rule_id}) due to incomplete or uncorroborated evidence. "
                f"Missing: {', '.join(missing_items) if missing_items else 'executable test or documentation corroboration'}."
            )
    else:
        human = f"Triage completed with outcome {outcome} under rule {rule_id}."

    # 2. Machine-Readable Explanation
    machine = {
        "rule_id": rule_id,
        "outcome": outcome,
        "mode": triage_mode,
        "supporting_evidence": [
            {
                "id": e.evidence_id,
                "type": e.evidence_type,
                "strength": e.strength,
                "polarity": e.polarity,
                "source": e.source_file,
            }
            for e in supporting_items
        ],
        "contradicting_evidence": [
            {
                "id": e.evidence_id,
                "type": e.evidence_type,
                "strength": e.strength,
                "polarity": e.polarity,
                "source": e.source_file,
            }
            for e in contradicting_items
        ],
        "missing_evidence": missing_items,
        "context": ctx,
    }

    return human, machine
