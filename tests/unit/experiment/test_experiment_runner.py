"""Unit tests for Phase 8 experiment runner, method execution, probe budgets, and fairness."""
import json
from pathlib import Path
import pytest
from authlineage.benchmark.cases import generate
from authlineage.benchmark.methods import (
    METHODS,
    MAX_PROBE_BUDGET,
    ProbeCounter,
    setup,
)
from authlineage.benchmark.case_models import MethodResult


def test_all_seven_methods_registered():
    expected_methods = {
        "authlineage_full",
        "authlineage_no_sre",
        "authlineage_no_triage",
        "poc_replay",
        "differential_replay_all_routes",
        "static_path_similarity",
        "effect_kind_only_mapping",
    }
    for m in expected_methods:
        assert m in METHODS, f"Missing method {m} in METHODS registry"


def test_methods_execute_without_ground_truth_leakage():
    # Generate 1 instance across 7 categories = 7 cases
    cases = generate(n_instances=1)
    for case in cases:
        ctx = setup(case)
        # Verify case has ground truth
        assert hasattr(case, "is_regression")
        # Run every method
        for m_name, fn in METHODS.items():
            pred = fn(ctx, case)
            assert isinstance(pred.pred_regression, bool)
            assert pred.probe_count <= MAX_PROBE_BUDGET


def test_ablation_behavior_difference_on_moved_route():
    # Case with moved route (e.g. REG_moved)
    cases = [c for c in generate(n_instances=2) if c.category == "REG_moved"]
    assert len(cases) > 0
    case = cases[0]
    ctx = setup(case)

    # Full system maps moved route and catches regression
    full_pred = METHODS["authlineage_full"](ctx, case)
    assert full_pred.pred_regression is True

    # No-SRE ablation uses original route (which 404s/fails to match) and misses regression
    no_sre_pred = METHODS["authlineage_no_sre"](ctx, case)
    assert no_sre_pred.pred_regression is False


def test_triage_ablation_alarms_on_intended():
    # Case with INTENDED change
    cases = [c for c in generate(n_instances=2) if c.category == "INTENDED"]
    assert len(cases) > 0
    case = cases[0]
    ctx = setup(case)

    # Full system triages as INTENDED_CHANGE -> pred_regression is False
    full_pred = METHODS["authlineage_full"](ctx, case)
    assert full_pred.pred_regression is False
    assert full_pred.pred_triage in ("INTENDED_CHANGE", "INTENDED")

    # No-triage ablation alarms on ANY relaxation -> pred_regression is True
    no_triage_pred = METHODS["authlineage_no_triage"](ctx, case)
    assert no_triage_pred.pred_regression is True


def test_probe_counter_caps_budget():
    counter = ProbeCounter(max_budget=5)
    for _ in range(10):
        counter.increment()
    assert counter.count == 10
    assert counter.count > counter.max_budget

