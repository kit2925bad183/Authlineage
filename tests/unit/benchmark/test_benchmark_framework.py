"""Unit tests for Controlled Benchmark framework, generators, and baselines (Phase 7 §4–§6)."""
import pytest

from authlineage.benchmark import (
    BENCHMARK_CATEGORIES,
    BenchmarkValidationError,
    build_manifest,
    derive_instance_seed,
    generate_benchmark_cases,
    get_ground_truth,
    run_evaluation_method,
    setup_benchmark_context,
    validate_benchmark_suite,
)


def test_all_seven_categories_present():
    cases = generate_benchmark_cases(n_instances=1, master_seed=123)
    assert len(cases) == 7
    categories_found = {c.category for c in cases}
    assert categories_found == set(BENCHMARK_CATEGORIES)


def test_deterministic_generation_reproducibility():
    cases_a = generate_benchmark_cases(n_instances=2, master_seed=42)
    cases_b = generate_benchmark_cases(n_instances=2, master_seed=42)
    assert len(cases_a) == len(cases_b) == 14

    for ca, cb in zip(cases_a, cases_b):
        assert ca.case_id == cb.case_id
        assert ca.instance_seed == cb.instance_seed
        assert ca.compute_fingerprint() == cb.compute_fingerprint()

    manifest_a = build_manifest(cases_a, master_seed=42)
    manifest_b = build_manifest(cases_b, master_seed=42)
    assert manifest_a.manifest_hash == manifest_b.manifest_hash


def test_different_master_seeds_diverge():
    cases_1 = generate_benchmark_cases(n_instances=1, master_seed=101)
    cases_2 = generate_benchmark_cases(n_instances=1, master_seed=202)
    assert cases_1[0].instance_seed != cases_2[0].instance_seed
    assert cases_1[0].compute_fingerprint() != cases_2[0].compute_fingerprint()


def test_ground_truth_semantics_and_independence():
    # Direct
    gt_direct = get_ground_truth("REG_direct")
    assert gt_direct["is_regression"] is True
    assert gt_direct["triage_label"] == "REGRESSION"
    assert gt_direct["expected_sre_mapping"] == "/api/docs/{id}"

    # Moved
    gt_moved = get_ground_truth("REG_moved")
    assert gt_moved["is_regression"] is True
    assert gt_moved["triage_label"] == "REGRESSION"
    assert "/v2/" in gt_moved["expected_sre_mapping"]

    # Bulk
    gt_bulk = get_ground_truth("REG_bulk")
    assert gt_bulk["is_regression"] is True
    assert "bulk" in gt_bulk["expected_sre_mapping"]

    # Intended
    gt_intended = get_ground_truth("INTENDED")
    assert gt_intended["is_regression"] is False
    assert gt_intended["triage_label"] == "INTENDED"

    # Uncertain
    gt_uncertain = get_ground_truth("UNCERTAIN")
    assert gt_uncertain["is_regression"] is False
    assert gt_uncertain["triage_label"] == "UNCERTAIN"

    # No change
    gt_nochange = get_ground_truth("NOCHANGE")
    assert gt_nochange["is_regression"] is False
    assert gt_nochange["triage_label"] == "NO_RELAXATION"


def test_benchmark_suite_validation_passes():
    cases = generate_benchmark_cases(n_instances=2, master_seed=777)
    validate_benchmark_suite(cases)


def test_benchmark_suite_validation_fails_on_missing_category():
    # Only 6 categories
    subset_cats = BENCHMARK_CATEGORIES[:-1]
    cases = generate_benchmark_cases(n_instances=1, master_seed=777, categories=subset_cats)
    with pytest.raises(BenchmarkValidationError) as exc_info:
        validate_benchmark_suite(cases)
    assert "missing mandatory categories" in str(exc_info.value)


def test_all_seven_methods_execute_with_standard_schema():
    cases = generate_benchmark_cases(n_instances=1, master_seed=42)
    # Pick a direct regression case and an intended case
    reg_case = next(c for c in cases if c.category == "REG_direct")
    intended_case = next(c for c in cases if c.category == "INTENDED")

    required_methods = [
        "authlineage_full",
        "authlineage_no_sre",
        "authlineage_no_triage",
        "poc_replay",
        "differential_replay_all_routes",
        "static_path_similarity",
        "effect_kind_only_mapping",
    ]

    for m_name in required_methods:
        res = run_evaluation_method(m_name, reg_case)
        assert res.method_id == m_name
        assert res.case_id == reg_case.case_id
        assert isinstance(res.pred_regression, bool)
        assert res.probe_count >= 0
        assert res.duration_ms >= 0.0

    # Test full method on intended case correctly classifies INTENDED
    res_intended = run_evaluation_method("authlineage_full", intended_case)
    assert res_intended.pred_regression is False
    assert res_intended.pred_triage == "INTENDED"


def test_probe_budget_accounting():
    cases = generate_benchmark_cases(n_instances=1, master_seed=42)
    case = cases[0]
    res = run_evaluation_method("authlineage_full", case)
    assert res.probe_count > 0
    assert res.probe_count <= 50  # Must adhere to maximum probe budget

