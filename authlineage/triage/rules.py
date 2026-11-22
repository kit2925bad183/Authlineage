"""Ordered decision rules for Policy Evolution Triage (Phase 6 §3.4).

Preserves the exact mandatory evaluation precedence:
  Rule 1: INSUFFICIENT (SRE abstained, mapping unstable, control failed, invalid evidence)
  Rule 2: NO_RELAXATION (Reliably verified that no authorization relaxation occurred)
  Rule 3: REGRESSION (Verified relaxation + strong anti-intent + no credible contradictory intent)
  Rule 4: INTENDED (Verified relaxation + executable test + corroborating documentation)
  Rule 5: UNCERTAIN (Contradictory evidence, single uncorroborated intent, or borderline relaxation)
"""
from __future__ import annotations

from typing import List, Tuple

from authlineage.triage.evidence import (
    count_independent_doc_sources,
    deduplicate_evidence,
    group_evidence,
)
from authlineage.triage.models import EvidenceItem, TriageInput, TriageOutcome
from authlineage.triage.modes import get_mode_policy


def evaluate_ordered_rules(
    inp: TriageInput,
) -> Tuple[TriageOutcome, str, List[EvidenceItem], List[EvidenceItem], List[str], str]:
    """Executes ordered triage rules and returns (outcome, rule_id, supporting, contradicting, missing, reason)."""
    policy = get_mode_policy(inp.mode)
    ev_items = deduplicate_evidence(inp.evidence_items)
    grouped = group_evidence(ev_items)

    anti_items = grouped["anti_intent"]
    test_items = grouped["executable_test"]
    doc_items = grouped["documentation"]
    commit_items = grouped["commit"]

    has_anti = len(anti_items) > 0
    has_test = len(test_items) > 0
    has_doc = count_independent_doc_sources(ev_items) >= 1
    has_commit = len(commit_items) > 0

    # -------------------------------------------------------------
    # RULE 1: INSUFFICIENT EVIDENCE
    # -------------------------------------------------------------
    if inp.mapping_outcome == "ABSTAIN":
        return "INSUFFICIENT", "R1_sre_abstain", [], [], ["sre_mapping"], "SRE route mapping abstained; cannot establish operation identity"

    if inp.mapping_outcome == "NOT_FOUND_VERIFIED":
        return "INSUFFICIENT", "R1_not_found", [], [], ["mapped_route"], "Operation not found on the evaluated application surface"

    if not inp.legit_control_ok:
        return "INSUFFICIENT", "R1_control_failed", [], [], ["legitimate_control_verification"], "Legitimate control probe failed; operation is broken or inaccessible to owner"

    if not inp.observation_stable:
        return "INSUFFICIENT", "R1_unstable_observation", [], [], ["stable_observations"], "Repeated probe observations were non-deterministic or unstable"

    # -------------------------------------------------------------
    # RULE 2: NO AUTHORIZATION RELAXATION
    # -------------------------------------------------------------
    if not inp.relaxed:
        return "NO_RELAXATION", "R2_no_relaxation", [], [], [], "No authorization relaxation was observed; policies remain enforced"

    # -------------------------------------------------------------
    # CONTRADICTION CHECK (Routes to UNCERTAIN under Rule 5)
    # -------------------------------------------------------------
    # Strong anti-intent contradicts credible intent (test or doc)
    if has_anti and (has_test or has_doc or has_commit):
        return (
            "UNCERTAIN",
            "R5_contradiction",
            anti_items + test_items + doc_items,
            commit_items if not (has_test or has_doc) else [],
            [],
            "Direct contradiction between strong anti-intent evidence and intent evidence",
        )

    # -------------------------------------------------------------
    # RULE 3: REGRESSION
    # -------------------------------------------------------------
    # Strong anti-intent exists and NO credible intent evidence contradicts it
    if has_anti and not (has_test or has_doc or has_commit):
        return (
            "REGRESSION",
            "R3_anti_intent",
            anti_items,
            [],
            [],
            "Verified relaxation supported by strong anti-intent evidence with no contradictory intent",
        )

    # -------------------------------------------------------------
    # RULE 4: INTENDED CHANGE
    # -------------------------------------------------------------
    # STRICT REQUIREMENT: BOTH executable test AND documentation
    if has_test and has_doc:
        supporting = test_items + doc_items
        return (
            "INTENDED",
            "R4_corroborated_intent",
            supporting,
            [],
            [],
            "Intentional change corroborated by both executable test assertions and documentation",
        )

    # -------------------------------------------------------------
    # RULE 5: UNCERTAIN (or Mode-Specific Presumption)
    # -------------------------------------------------------------
    # Case A: Commit message alone (NEVER yields INTENDED)
    if has_commit and not has_test and not has_doc:
        return (
            "UNCERTAIN",
            "R5_commit_only",
            commit_items,
            [],
            ["executable_test", "release_note_or_changelog"],
            "Developer commit message alone is insufficient to prove intentional authorization relaxation",
        )

    # Case B: Executable test alone without documentation
    if has_test and not has_doc:
        return (
            "UNCERTAIN",
            "R5_test_only",
            test_items,
            [],
            ["release_note_or_changelog"],
            "Executable test exists but lacks corroborating documentation or release notes",
        )

    # Case C: Documentation alone without executable test
    if has_doc and not has_test:
        rule_tag = "R5_strict_doc_only" if policy.strict_document_scrutiny else "R5_doc_only"
        return (
            "UNCERTAIN",
            rule_tag,
            doc_items,
            [],
            ["test_asserts_new_access"],
            "Documentation exists but lacks executable test asserting the newly permitted access",
        )

    # Case D: No decisive anti-intent and no intent evidence at all
    if not has_anti and not has_test and not has_doc and not has_commit:
        if policy.presume_regression_on_unexplained_relaxation:
            # Lenient mode assumes unexplained relaxation is a regression
            return (
                "REGRESSION",
                "R5_lenient_presumption",
                [],
                [],
                ["documentation", "executable_test", "commit_msg"],
                "Relaxation observed with zero intent evidence; classified as REGRESSION under lenient mode",
            )
        return (
            "UNCERTAIN",
            "R5_no_evidence",
            [],
            [],
            ["fix_hunk_or_test_evidence"],
            "Relaxation observed but insufficient decisive evidence exists to classify as REGRESSION or INTENDED",
        )

    # Fallback to UNCERTAIN
    return "UNCERTAIN", "R5_fallback", [], [], [], "Evidence combination requires manual security review"
