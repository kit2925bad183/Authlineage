"""Unit tests for SRE soft evidence and weighted scoring (Phase 5 §7, §13).

Covers:
  - E4: Response schema similarity
  - Column-set similarity
  - Score calculation and normalization
  - Threshold behavior
  - Weight validation
  - Determinism
"""
import pytest

from authlineage.sre.exceptions import InvalidWeightsError
from authlineage.sre.scoring import (
    calculate_score,
    compute_column_similarity,
    compute_schema_similarity,
    validate_weights,
)


class TestResponseSchemaSimilarity:
    """Tests E4 response schema similarity calculation."""

    def test_identical_schemas_return_one(self):
        """Identical field key sets yield 1.0."""
        s1 = {"id", "title", "owner", "state"}
        s2 = {"id", "title", "owner", "state"}
        assert compute_schema_similarity(s1, s2) == 1.0

    def test_disjoint_schemas_return_zero(self):
        """Completely disjoint schemas yield 0.0."""
        s1 = {"id", "title"}
        s2 = {"error", "code"}
        assert compute_schema_similarity(s1, s2) == 0.0

    def test_partial_schema_overlap(self):
        """Overlapping schemas return exact Jaccard similarity."""
        s1 = {"id", "title", "extra"}  # 3 keys
        s2 = {"id", "title", "other"}  # 3 keys
        # intersection = 2, union = 4 -> 0.5
        assert compute_schema_similarity(s1, s2) == 0.5

    def test_empty_schemas_return_zero(self):
        """Empty schema yields 0.0."""
        assert compute_schema_similarity(set(), {"id"}) == 0.0


class TestColumnSimilarity:
    """Tests column-set similarity for state mutations."""

    def test_read_operations_return_one(self):
        """Read operations with transition 'none' return 1.0."""
        assert compute_column_similarity([], [], transition_class="none") == 1.0

    def test_mutation_with_identical_columns(self):
        """Matching modified columns yield 1.0."""
        cand_cols = ["title", "description"]
        ref_cols = ["title", "description"]
        assert compute_column_similarity(cand_cols, ref_cols, transition_class="field-update") == 1.0

    def test_mutation_with_partial_columns(self):
        """Partially overlapping modified columns return Jaccard similarity."""
        cand_cols = ["title"]
        ref_cols = ["title", "description"]
        # intersection = 1, union = 2 -> 0.5
        assert compute_column_similarity(cand_cols, ref_cols, transition_class="field-update") == 0.5

    def test_mutation_with_no_modified_columns(self):
        """Empty modified column list for field-update yields 0.0."""
        assert compute_column_similarity([], ["title"], transition_class="field-update") == 0.0


class TestWeightValidationAndScoreCalculation:
    """Tests weight validation and deterministic score calculation."""

    def test_default_weights_normalized(self):
        """Default weights normalize to sum = 1.0."""
        w = validate_weights(None)
        assert sum(w.values()) == pytest.approx(1.0)
        assert w["cols"] == pytest.approx(0.6)
        assert w["schema"] == pytest.approx(0.4)

    def test_custom_weights_normalized(self):
        """Custom unnormalized weights are scaled proportionately."""
        w = validate_weights({"cols": 3.0, "schema": 1.0})
        assert w["cols"] == pytest.approx(0.75)
        assert w["schema"] == pytest.approx(0.25)

    def test_negative_weight_raises_invalid_weights_error(self):
        """Negative weight raises InvalidWeightsError."""
        with pytest.raises(InvalidWeightsError):
            validate_weights({"cols": -0.5, "schema": 0.5})

    def test_zero_total_weight_raises_invalid_weights_error(self):
        """All-zero weights raise InvalidWeightsError."""
        with pytest.raises(InvalidWeightsError):
            validate_weights({"cols": 0.0, "schema": 0.0})

    def test_score_calculation_deterministic(self):
        """Score is reproducible and clamped between 0 and 1."""
        score1 = calculate_score(e4_schema=0.8, e6_cols=1.0, weights={"cols": 0.6, "schema": 0.4})
        score2 = calculate_score(e4_schema=0.8, e6_cols=1.0, weights={"cols": 0.6, "schema": 0.4})
        # 0.6 * 1.0 + 0.4 * 0.8 = 0.6 + 0.32 = 0.92
        assert score1 == 0.92
        assert score1 == score2

    def test_score_clamped_to_one(self):
        """Score cannot exceed 1.0."""
        assert calculate_score(e4_schema=1.5, e6_cols=1.5) == 1.0

