"""Unit tests for the statistical building blocks of scripts/analyse_clustered.py."""
import numpy as np
import pandas as pd
import pytest

import analyse_clustered as ac


def test_holm_matches_hand_computation():
    # p sorted: 0.005(x4)=0.02, 0.01(x3)=0.03, 0.03(x2)=0.06, 0.04(x1)=0.04 -> monotone 0.06
    assert ac.holm([0.01, 0.04, 0.03, 0.005]) == pytest.approx([0.03, 0.06, 0.06, 0.02])


def test_holm_caps_at_one():
    assert ac.holm([0.9, 0.8]) == pytest.approx([1.0, 1.0])


def test_sign_flip_exact_all_positive():
    p, method, k = ac.sign_flip_pvalue(np.array([1, 1, 1, 0, 0]), np.random.default_rng(0), 1000)
    assert k == 3 and method.startswith("exact")
    assert p == pytest.approx(1 / 8)


def test_sign_flip_exact_balanced_is_large():
    p, _, _ = ac.sign_flip_pvalue(np.array([1, -1, 1, -1]), np.random.default_rng(0), 1000)
    assert p > 0.5


def test_sign_flip_degenerate():
    p, method, k = ac.sign_flip_pvalue(np.zeros(5), np.random.default_rng(0), 1000)
    assert p == 1.0 and k == 0 and "degenerate" in method


def test_sign_flip_monte_carlo_floor():
    n_mc = 5000
    p, method, k = ac.sign_flip_pvalue(np.ones(30), np.random.default_rng(0), n_mc)
    assert method.startswith("Monte Carlo") and k == 30
    assert p == pytest.approx(1 / (n_mc + 1))   # all 2^30 flips but one are smaller


def _toy():
    return pd.DataFrame({"n": [2, 2, 1, 3], "ya": [2, 1, 1, 2], "yb": [1, 0, 0, 2],
                         "sa": [2, 1, 1, 2], "sb": [1, 0, 0, 2]}, index=[1, 2, 3, 4])


def test_bootstrap_deterministic_with_seed():
    a = ac.bootstrap(_toy(), 500, np.random.default_rng(42))
    b = ac.bootstrap(_toy(), 500, np.random.default_rng(42))
    assert np.array_equal(a, b)


def test_bootstrap_resamples_whole_clusters():
    bv = ac.bootstrap(_toy(), 2000, np.random.default_rng(1))
    # every resampled rate must be a ratio of cluster sums -> within [0,1]
    assert np.all((bv[:, 0] >= 0) & (bv[:, 0] <= 1))


def test_rates():
    ra, rb = ac.rates(_toy())
    assert ra == pytest.approx(6 / 8) and rb == pytest.approx(3 / 8)
