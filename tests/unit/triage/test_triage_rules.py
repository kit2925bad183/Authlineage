"""Unit tests for Policy Evolution Triage ordered decision rules (Phase 6 §3.4, §8).

Verifies the 5 distinct outcomes in strict precedence order:
  Rule 1: INSUFFICIENT (SRE abstention, unstable observations, control failures)
  Rule 2: NO_RELAXATION (Reliably verified no relaxation)
  Rule 3: REGRESSION (Strong anti-intent without contradictory intent)
  Rule 4: INTENDED (Executable test AND documentation)
  Rule 5: UNCERTAIN (Contradictory, uncorroborated, single intent source)
"""
import pytest

from authlineage.triage.models import EvidenceItem, TriageInput
from authlineage.triage.triage import triage_policy_change


def _make_input(
    mapping_outcome: str = "MATCHED",
    relaxed: bool = True,
    legit_control_ok: bool = True,
    observation_stable: bool = True,
    evidence_types: list[str] | None = None,
    mode: str = "default",
) -> TriageInput:
    ev_types = evidence_types or []
    items = [
        EvidenceItem(
            evidence_id=f"ev_{i}_{t}",
            evidence_type=t,
            description=f"Evidence {t}",
            verified=True,
            provenance={"test": True},
        )
        for i, t in enumerate(ev_types)
    ]
    return TriageInput(
        mapping_outcome=mapping_outcome,
        relaxed=relaxed,
        legit_control_ok=legit_control_ok,
        observation_stable=observation_stable,
        evidence_items=items,
        mode=mode,
    )


class TestTriageOrderedRules:
    """Tests the exact decision rules in ordered sequence."""

    def test_case_1_sre_abstention_returns_insufficient(self):
        """Rule 1: SRE abstention must return INSUFFICIENT."""
        inp = _make_input(mapping_outcome="ABSTAIN", relaxed=True, evidence_types=["fix_hunk_removed"])
        res = triage_policy_change(inp)
        assert res.outcome == "INSUFFICIENT"
        assert "sre_abstain" in res.rule_id

    def test_case_2_unstable_mapping_returns_insufficient(self):
        """Rule 1: Unstable observations must return INSUFFICIENT."""
        inp = _make_input(observation_stable=False, relaxed=True, evidence_types=["fix_hunk_removed"])
        res = triage_policy_change(inp)
        assert res.outcome == "INSUFFICIENT"
        assert "unstable" in res.rule_id

    def test_case_3_failed_legitimate_control_returns_insufficient(self):
        """Rule 1: Failed legitimate control probe must return INSUFFICIENT."""
        inp = _make_input(legit_control_ok=False, relaxed=True, evidence_types=["fix_hunk_removed"])
        res = triage_policy_change(inp)
        assert res.outcome == "INSUFFICIENT"
        assert "control_failed" in res.rule_id

    def test_case_4_verified_no_relaxation_returns_no_relaxation(self):
        """Rule 2: When no relaxation occurred, return NO_RELAXATION."""
        inp = _make_input(relaxed=False, evidence_types=["fix_hunk_removed"])
        res = triage_policy_change(inp)
        assert res.outcome == "NO_RELAXATION"
        assert "no_relaxation" in res.rule_id

    def test_case_5_removed_fix_hunk_returns_regression(self):
        """Rule 3: Removed fix hunk with no credible intent returns REGRESSION."""
        inp = _make_input(evidence_types=["fix_hunk_removed"])
        res = triage_policy_change(inp)
        assert res.outcome == "REGRESSION"
        assert "anti_intent" in res.rule_id
        assert len(res.supporting_evidence_ids) >= 1

    def test_case_6_localized_relaxation_returns_regression(self):
        """Rule 3: Localized relaxation with no credible intent returns REGRESSION."""
        inp = _make_input(evidence_types=["relaxation_localized"])
        res = triage_policy_change(inp)
        assert res.outcome == "REGRESSION"

    def test_case_7_later_restoration_returns_regression(self):
        """Rule 3: Later fix restored with no credible intent returns REGRESSION."""
        inp = _make_input(evidence_types=["later_fix_restored"])
        res = triage_policy_change(inp)
        assert res.outcome == "REGRESSION"

    def test_case_8_executable_test_plus_documentation_returns_intended(self):
        """Rule 4: Executable test + documentation returns INTENDED."""
        inp = _make_input(evidence_types=["test_asserts_new_access", "release_note"])
        res = triage_policy_change(inp)
        assert res.outcome == "INTENDED"
        assert "corroborated_intent" in res.rule_id

    def test_case_8b_executable_test_plus_changelog_returns_intended(self):
        """Rule 4: Executable test + changelog returns INTENDED."""
        inp = _make_input(evidence_types=["test_asserts_new_access", "changelog"])
        res = triage_policy_change(inp)
        assert res.outcome == "INTENDED"

    def test_case_9_commit_message_alone_never_returns_intended(self):
        """Rule 5: Commit message alone must NEVER return INTENDED."""
        inp = _make_input(evidence_types=["commit_msg"])
        res = triage_policy_change(inp)
        assert res.outcome == "UNCERTAIN"
        assert res.outcome != "INTENDED"
        assert "commit_only" in res.rule_id

    def test_case_10_documentation_alone_returns_uncertain(self):
        """Rule 5: Documentation alone without executable test returns UNCERTAIN."""
        inp = _make_input(evidence_types=["release_note", "changelog"])
        res = triage_policy_change(inp)
        assert res.outcome == "UNCERTAIN"
        assert "doc_only" in res.rule_id

    def test_case_11_executable_test_alone_returns_uncertain(self):
        """Rule 5: Executable test alone without documentation returns UNCERTAIN."""
        inp = _make_input(evidence_types=["test_asserts_new_access"])
        res = triage_policy_change(inp)
        assert res.outcome == "UNCERTAIN"
        assert "test_only" in res.rule_id

    def test_case_12_contradictory_anti_intent_and_intent_returns_uncertain(self):
        """Rule 5: Strong anti-intent contradicting intent returns UNCERTAIN."""
        inp = _make_input(evidence_types=["fix_hunk_removed", "release_note"])
        res = triage_policy_change(inp)
        assert res.outcome == "UNCERTAIN"
        assert "contradiction" in res.rule_id

    def test_case_17_deterministic_byte_identical_output(self):
        """Deterministic fingerprint and output consistency over repeated calls."""
        inp1 = _make_input(evidence_types=["fix_hunk_removed"])
        inp2 = _make_input(evidence_types=["fix_hunk_removed"])

        res1 = triage_policy_change(inp1)
        res2 = triage_policy_change(inp2)

        assert res1.input_fingerprint == res2.input_fingerprint
        assert res1.result_fingerprint == res2.result_fingerprint
        assert res1.outcome == res2.outcome
        assert res1.rule_id == res2.rule_id

    def test_case_18_different_evidence_produces_updated_result(self):
        """Altering evidence updates outcome and fingerprint."""
        inp_reg = _make_input(evidence_types=["fix_hunk_removed"])
        inp_int = _make_input(evidence_types=["test_asserts_new_access", "release_note"])

        res_reg = triage_policy_change(inp_reg)
        res_int = triage_policy_change(inp_int)

        assert res_reg.outcome == "REGRESSION"
        assert res_int.outcome == "INTENDED"
        assert res_reg.result_fingerprint != res_int.result_fingerprint
