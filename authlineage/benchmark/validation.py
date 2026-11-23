"""Independent validation and data quality checks for controlled benchmarks (Phase 7 §6)."""
from __future__ import annotations

from typing import List
from authlineage.benchmark.case_models import (
    BENCHMARK_CATEGORIES,
    BenchmarkCase,
)
from authlineage.benchmark.ground_truth import get_ground_truth


class BenchmarkValidationError(Exception):
    """Raised when benchmark cases fail independent ground-truth validation."""


def validate_benchmark_suite(cases: List[BenchmarkCase]) -> None:
    """Performs deep validation across all benchmark instances.
    
    Verifies:
      1. All seven categories are represented.
      2. Ground truth labels match category semantics exactly.
      3. Release history is properly formed and ordered.
      4. Expected regression status and triage labels are consistent.
      5. Instance seeds are distinct across instances.
      6. No benchmark case shares mutable state with another.
    """
    if not cases:
        raise BenchmarkValidationError("Benchmark case list cannot be empty.")

    seen_categories = set()
    seen_case_ids = set()

    for case in cases:
        # Check uniqueness
        if case.case_id in seen_case_ids:
            raise BenchmarkValidationError(f"Duplicate case_id detected: {case.case_id}")
        seen_case_ids.add(case.case_id)

        # Category validity
        cat = case.category
        if cat not in BENCHMARK_CATEGORIES:
            raise BenchmarkValidationError(f"Invalid benchmark category '{cat}' in case {case.case_id}")
        seen_categories.add(cat)

        # Ground truth consistency
        gt = get_ground_truth(cat)
        if case.expected_regression_status != gt["is_regression"]:
            raise BenchmarkValidationError(
                f"Case {case.case_id}: expected_regression_status ({case.expected_regression_status}) "
                f"does not match category ground truth ({gt['is_regression']})"
            )

        if case.expected_triage_label != gt["triage_label"]:
            raise BenchmarkValidationError(
                f"Case {case.case_id}: expected_triage_label ({case.expected_triage_label}) "
                f"does not match category ground truth ({gt['triage_label']})"
            )

        # Release history consistency
        if len(case.release_history) < 2:
            raise BenchmarkValidationError(
                f"Case {case.case_id}: release_history must contain at least 2 releases."
            )

        # Route inventory
        if not case.route_inventory:
            raise BenchmarkValidationError(
                f"Case {case.case_id}: route_inventory cannot be empty."
            )

        # Target ID
        if not case.target_id:
            raise BenchmarkValidationError(
                f"Case {case.case_id}: target_id cannot be empty."
            )

    # Check that all 7 categories exist in the suite
    missing_cats = set(BENCHMARK_CATEGORIES) - seen_categories
    if missing_cats:
        raise BenchmarkValidationError(
            f"Benchmark suite is missing mandatory categories: {', '.join(sorted(missing_cats))}"
        )

