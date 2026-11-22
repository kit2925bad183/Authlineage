"""M6 — Policy-Evolution-Aware Triage (Phase 4 §C, PET-CLASSIFY).

Classifies an observed relaxation into REGRESSION / INTENDED / UNCERTAIN / INSUFFICIENT using ordered
rules over typed evidence. No ML, no LLM. A commit message alone can never establish intent; a failed
legitimate control never yields REGRESSION. Produces a machine-readable explanation.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Optional

Label = Literal["REGRESSION", "INTENDED", "UNCERTAIN", "INSUFFICIENT", "NO_RELAXATION", "OPERATION_NOT_FOUND"]


@dataclass
class Evidence:
    """Evidence pack for one (fix, later-release) case. Booleans come from Stage-4 collectors / repo scan.

    In the controlled benchmark these are set by construction; in a real study they come from git/diff,
    changelogs, tests and the SRE consistency signal.
    """
    mapping_outcome: str                      # MATCHED / MATCHED_WEAK / NOT_FOUND_VERIFIED / ABSTAIN
    observation_stable: bool = True
    legit_control_ok: bool = True
    relaxed: bool = False                     # a flip-set class is ALLOWED again on a matched route
    fix_hunk_removed: bool = False            # E1 (anti-intent, strong)
    relaxation_localized: bool = False        # E6 localized: only some equivalent routes relaxed (anti-intent)
    commit_msg_intent: bool = False           # E2 (weak intent)
    release_note_intent: bool = False         # E3 (weak-med intent)
    changelog_intent: bool = False            # E4 (weak-med intent, counts with E3 as one source)
    test_asserts_new_access: bool = False     # E5 (strong, executable intent)
    later_fix_restored: bool = False          # a subsequent fix/advisory restored the denial (anti-intent, strong)


@dataclass
class TriageResult:
    label: Label
    rule_id: str
    evidence: list[dict] = field(default_factory=list)
    low_confidence: bool = False
    explanation: str = ""


def _count_doc_sources(e: Evidence) -> int:
    # E3 and E4 count as one source if both present (one often copied from the other); E2 adds weakly.
    doc = 1 if (e.release_note_intent or e.changelog_intent) else 0
    return doc + (1 if e.commit_msg_intent else 0)


def classify(e: Evidence, strictness: str = "default") -> TriageResult:
    ev: list[dict] = []

    def add(eid, pol, strength, val):
        if val:
            ev.append({"id": eid, "polarity": pol, "strength": strength})

    # 0) observation must be established
    if e.mapping_outcome == "ABSTAIN":
        return TriageResult("INSUFFICIENT", "R0a", explanation="route mapping abstained")
    if e.mapping_outcome == "NOT_FOUND_VERIFIED":
        return TriageResult("OPERATION_NOT_FOUND", "R0b", explanation="operation not found on known surface")
    if not e.observation_stable:
        return TriageResult("INSUFFICIENT", "R0c", explanation="unstable repeated observations")
    if not e.legit_control_ok:
        return TriageResult("INSUFFICIENT", "R0d", explanation="legitimate control failed (operation broken, not relaxed)")
    if not e.relaxed:
        return TriageResult("NO_RELAXATION", "R0e", explanation="no flip-set class allowed again")

    add("E1", "anti", "strong", e.fix_hunk_removed)
    add("E6", "anti", "strong", e.relaxation_localized)
    add("E_laterfix", "anti", "strong", e.later_fix_restored)
    add("E5", "intent", "strong", e.test_asserts_new_access)
    add("E3", "intent", "medium", e.release_note_intent)
    add("E4", "intent", "medium", e.changelog_intent)
    add("E2", "intent", "weak", e.commit_msg_intent)

    anti_strong = e.fix_hunk_removed or e.relaxation_localized or e.later_fix_restored
    intent_exec = e.test_asserts_new_access
    intent_doc = _count_doc_sources(e)
    low = e.mapping_outcome == "MATCHED_WEAK"

    # ordered rules (Phase 4 §C4)
    if anti_strong and (intent_exec or intent_doc >= 1):
        return TriageResult("UNCERTAIN", "R1", ev, low, "contradictory strong anti-intent and intent evidence")
    if anti_strong:
        return TriageResult("REGRESSION", "R2", ev, low, "strong anti-intent evidence, no credible intent")
    if intent_exec and intent_doc >= 1:
        return TriageResult("INTENDED", "R3", ev, low, "corroborated intent: executable test + documentation")
    if intent_exec or intent_doc >= 1:
        if strictness == "strict" and not intent_exec:
            return TriageResult("UNCERTAIN", "R4s", ev, low, "single documentary intent source under strict mode")
        return TriageResult("UNCERTAIN", "R4", ev, low, "single intent source; not corroborated")
    # no strong anti, no intent
    if strictness == "lenient":
        return TriageResult("REGRESSION", "R5l", ev, low, "relaxation with no intent evidence (lenient)")
    return TriageResult("UNCERTAIN", "R5", ev, low, "relaxation but no decisive evidence either way")
