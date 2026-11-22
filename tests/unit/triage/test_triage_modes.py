"""Unit tests for Triage Modes: default, strict, and lenient (Phase 6 §4, §8 Case 16).

Verifies mode-specific policies and safety invariants:
  1. Default: Balanced evaluation. Unexplained relaxation yields UNCERTAIN.
  2. Strict: High burden. Documentation alone yields UNCERTAIN under R5_strict_doc_only.
  3. Lenient: Defensive. Unexplained relaxation yields REGRESSION (R5_lenient_presumption).
  4. Invariant: Commit message alone NEVER yields INTENDED in ANY mode.
  5. Invariant: SRE abstention ALWAYS yields INSUFFICIENT in ALL modes.
"""
import pytest

from authlineage.triage.models import EvidenceItem, TriageInput
from authlineage.triage.triage import triage_policy_change


def _input_with_mode(mode: str, ev_types: list[str] | None = None, mapping_outcome: str = "MATCHED") -> TriageInput:
    items = [
        EvidenceItem(
            evidence_id=f"ev_{i}",
            evidence_type=t,
            description=f"Evidence {t}",
            verified=True,
        )
        for i, t in enumerate(ev_types or [])
    ]
    return TriageInput(
        mapping_outcome=mapping_outcome,
        relaxed=True,
        legit_control_ok=True,
        observation_stable=True,
        evidence_items=items,
        mode=mode,
    )


class TestTriageModes:
    """Verifies mode policies and safety invariants."""

    def test_default_mode_unexplained_relaxation_yields_uncertain(self):
        """In default mode, relaxation without decisive evidence yields UNCERTAIN."""
        inp = _input_with_mode("default", ev_types=[])
        res = triage_policy_change(inp)
        assert res.outcome == "UNCERTAIN"
        assert "no_evidence" in res.rule_id

    def test_strict_mode_unexplained_relaxation_yields_uncertain(self):
        """In strict mode, relaxation without decisive evidence yields UNCERTAIN."""
        inp = _input_with_mode("strict", ev_types=[])
        res = triage_policy_change(inp)
        assert res.outcome == "UNCERTAIN"

    def test_strict_mode_documentation_alone_strictly_uncertain(self):
        """In strict mode, documentation alone yields UNCERTAIN under R5_strict_doc_only."""
        inp = _input_with_mode("strict", ev_types=["release_note"])
        res = triage_policy_change(inp)
        assert res.outcome == "UNCERTAIN"
        assert res.rule_id == "R5_strict_doc_only"

    def test_lenient_mode_unexplained_relaxation_yields_regression(self):
        """In lenient mode, relaxation with zero intent evidence is classified as REGRESSION (R5_lenient_presumption)."""
        inp = _input_with_mode("lenient", ev_types=[])
        res = triage_policy_change(inp)
        assert res.outcome == "REGRESSION"
        assert "lenient_presumption" in res.rule_id

    def test_lenient_mode_preserves_commit_alone_safety_invariant(self):
        """CRITICAL INVARIANT: In lenient mode, commit message alone NEVER yields INTENDED."""
        inp = _input_with_mode("lenient", ev_types=["commit_msg"])
        res = triage_policy_change(inp)
        assert res.outcome == "UNCERTAIN"
        assert res.outcome != "INTENDED"

    def test_lenient_mode_preserves_sre_abstain_safety_invariant(self):
        """CRITICAL INVARIANT: In lenient mode, SRE abstention still returns INSUFFICIENT."""
        inp = _input_with_mode("lenient", ev_types=[], mapping_outcome="ABSTAIN")
        res = triage_policy_change(inp)
        assert res.outcome == "INSUFFICIENT"

    def test_all_modes_require_both_test_and_docs_for_intended(self):
        """CRITICAL INVARIANT: All 3 modes require BOTH executable test AND documentation for INTENDED."""
        for mode in ("default", "strict", "lenient"):
            inp_test_only = _input_with_mode(mode, ev_types=["test_asserts_new_access"])
            res_test_only = triage_policy_change(inp_test_only)
            assert res_test_only.outcome == "UNCERTAIN", f"Failed for mode {mode}"

            inp_both = _input_with_mode(mode, ev_types=["test_asserts_new_access", "release_note"])
            res_both = triage_policy_change(inp_both)
            assert res_both.outcome == "INTENDED", f"Failed for mode {mode}"
