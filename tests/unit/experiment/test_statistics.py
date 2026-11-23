"""Unit tests for Phase 8 clustered statistical analysis (cluster bootstrap & sign-flip test)."""
import numpy as np
import pytest
from scripts.run_experiment import (
    cluster_bootstrap_f1,
    cluster_sign_flip_test,
    select_strongest_baseline,
)


def test_cluster_bootstrap_fixed_seed_determinism():
    rows = [
        (101, True, True),
        (101, False, False),
        (102, True, True),
        (102, True, False),
        (103, False, False),
    ]
    rng1 = np.random.default_rng(42)
    ci1 = cluster_bootstrap_f1(rows, rng1, B=200)

    rng2 = np.random.default_rng(42)
    ci2 = cluster_bootstrap_f1(rows, rng2, B=200)

    assert ci1 == ci2
    assert 0.0 <= ci1[0] <= ci1[1] <= 1.0


def test_cluster_bootstrap_perfect_data():
    rows = [
        (101, True, True),
        (102, True, True),
        (103, True, True),
    ]
    rng = np.random.default_rng(42)
    ci = cluster_bootstrap_f1(rows, rng, B=200)
    assert ci == (1.0, 1.0)


def test_cluster_sign_flip_exact_small_clusters():
    # 3 clusters, all favoring method_a (diff = [1, 2, 1])
    per_case = [
        {"seed": 1, "gt_regression": True, "method_a": {"reg": True}, "method_b": {"reg": False}},
        {"seed": 2, "gt_regression": True, "method_a": {"reg": True}, "method_b": {"reg": False}},
        {"seed": 2, "gt_regression": False, "method_a": {"reg": False}, "method_b": {"reg": True}},
        {"seed": 3, "gt_regression": True, "method_a": {"reg": True}, "method_b": {"reg": False}},
    ]
    rng = np.random.default_rng(42)
    res = cluster_sign_flip_test(per_case, "method_a", "method_b", rng)
    assert res["clusters"] == 3
    assert res["nonzero_discordant_clusters"] == 3
    assert res["clusters_favour_a"] == 3
    assert res["clusters_favour_b"] == 0
    # For 3 clusters, 2^3 = 8 sign flips. Only (+, +, +) has sum >= obs. p = 1/8 = 0.125
    assert res["p_one_sided"] == 0.125
    assert "exact" in res["method"]


def test_cluster_sign_flip_degenerate_no_discordance():
    per_case = [
        {"seed": 1, "gt_regression": True, "method_a": {"reg": True}, "method_b": {"reg": True}},
        {"seed": 2, "gt_regression": False, "method_a": {"reg": False}, "method_b": {"reg": False}},
    ]
    rng = np.random.default_rng(42)
    res = cluster_sign_flip_test(per_case, "method_a", "method_b", rng)
    assert res["nonzero_discordant_clusters"] == 0
    assert res["p_one_sided"] == 1.0
    assert "degenerate" in res["method"]


def test_cluster_sign_flip_monte_carlo_for_large_clusters():
    # 25 clusters (> 20 threshold)
    per_case = []
    for s in range(25):
        per_case.append({
            "seed": s,
            "gt_regression": True,
            "method_a": {"reg": True},
            "method_b": {"reg": False},
        })
    rng = np.random.default_rng(42)
    res = cluster_sign_flip_test(per_case, "method_a", "method_b", rng, n_mc=1000)
    assert res["clusters"] == 25
    assert res["nonzero_discordant_clusters"] == 25
    assert res["p_one_sided"] < 0.01
    assert "MC" in res["method"]


def test_select_strongest_baseline_deterministic_tie_breaker():
    metrics = {
        "poc_replay": {"f1": 0.500},
        "differential_replay_all_routes": {"f1": 0.800},
        "static_path_similarity": {"f1": 0.500},
        "effect_kind_only_mapping": {"f1": 0.800},
    }
    # Both differential_replay_all_routes and effect_kind_only_mapping have F1 = 0.800.
    # Alphabetical order: 'differential_replay_all_routes' < 'effect_kind_only_mapping'
    best_method, best_f1 = select_strongest_baseline(metrics)
    assert best_method == "differential_replay_all_routes"
    assert best_f1 == 0.800
