"""Unit tests for SRE data models and typed outcome representations (Phase 5 §10, §13).

Covers:
  - Candidate model structure and defaults
  - HardConstraintEvidence evaluation
  - SoftScoreEvidence evaluation
  - MappingResult properties and typed outcomes:
    MATCHED, MATCHED_WEAK, NOT_FOUND_VERIFIED, ABSTAIN
"""
import pytest

from authlineage.sre.models import (
    Candidate,
    HardConstraintEvidence,
    MappingResult,
    SoftScoreEvidence,
)


class TestCandidateModel:
    """Tests Candidate data model properties."""

    def test_candidate_key(self):
        """Candidate key formats method and path canonical string."""
        c = Candidate(method="get", path="/api/v1/docs/{id}")
        assert c.key() == "GET /api/v1/docs/{id}"
        assert c.decision == "UNKNOWN"
        assert c.score == 0.0

    def test_candidate_defaults(self):
        """Default values preserve safe state."""
        c = Candidate(method="POST", path="/api/docs")
        assert c.e1_method is False
        assert c.e2_identity is None
        assert c.e5_effect is False
        assert c.hard is False


class TestHardConstraintEvidence:
    """Tests HardConstraintEvidence composite evaluation."""

    def test_all_passed(self):
        """Returns True when all 4 hard constraints pass."""
        ev = HardConstraintEvidence(
            e1_method=True,
            e2_identity=True,
            e5_effect=True,
            e6_transition=True,
        )
        assert ev.passed is True

    def test_identity_none_not_passed(self):
        """If e2_identity is None (indeterminate), passed is False."""
        ev = HardConstraintEvidence(
            e1_method=True,
            e2_identity=None,
            e5_effect=True,
            e6_transition=True,
        )
        assert ev.passed is False

    def test_one_hard_constraint_failure(self):
        """If any constraint is False, passed is False."""
        ev = HardConstraintEvidence(
            e1_method=True,
            e2_identity=True,
            e5_effect=False,
            e6_transition=True,
        )
        assert ev.passed is False


class TestMappingResultModel:
    """Tests MappingResult properties and outcome typing."""

    def test_has_match_property(self):
        """has_match is True for MATCHED and MATCHED_WEAK."""
        c = Candidate(method="GET", path="/api/docs/{id}", decision="MATCH", score=0.9)
        r_matched = MappingResult(outcome="MATCHED", matched=[c])
        assert r_matched.has_match is True
        assert r_matched.strong_match == c

        r_weak = MappingResult(outcome="MATCHED_WEAK", weak=[c])
        assert r_weak.has_match is True
        assert r_weak.strong_match is None

        r_not_found = MappingResult(outcome="NOT_FOUND_VERIFIED")
        assert r_not_found.has_match is False

        r_abstain = MappingResult(outcome="ABSTAIN")
        assert r_abstain.has_match is False

