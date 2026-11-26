"""
Phase 17 Acceptance Tests: Statistical Significance & Hypothesis Verification.
Verifies cluster sign-flip permutation tests, bootstrap resamples, and research hypotheses.
"""

import json
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
STATISTICAL_TESTS_PATH = REPO_ROOT / "experiments" / "results" / "controlled" / "statistical_tests.json"


@pytest.fixture
def stat_data():
    assert STATISTICAL_TESTS_PATH.exists(), f"Missing statistical tests file at {STATISTICAL_TESTS_PATH}"
    with open(STATISTICAL_TESTS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def test_headline_statistical_significance(stat_data):
    """Verify cluster sign-flip test demonstrates statistically significant superiority."""
    headline = stat_data["headline_comparison"]
    assert headline["strongest_baseline_selected"] == "differential_replay_all_routes"
    assert headline["clusters"] == 30
    assert headline["clusters_favour_a"] == 30, "All 30 clusters must strictly favor AuthLineage"
    assert headline["clusters_favour_b"] == 0, "Zero clusters favor baseline"
    assert headline["p_one_sided"] < 0.05, f"p-value must be < 0.05, got {headline['p_one_sided']}"
    assert headline["p_one_sided"] <= 1e-4, f"p-value must be <= 0.0001, got {headline['p_one_sided']}"


def test_all_five_hypotheses_supported(stat_data):
    """Verify all 5 formal research hypotheses are marked SUPPORTED."""
    hypotheses = stat_data["hypotheses"]
    expected_hypotheses = [
        "H1_full_vs_ablations",
        "H2_sre_recall_gain",
        "H3_triage_fpr_reduction",
        "H4_statistical_significance",
        "H5_reproducibility",
    ]
    for h in expected_hypotheses:
        assert h in hypotheses, f"Missing hypothesis {h}"
        assert hypotheses[h]["status"] == "SUPPORTED", f"Hypothesis {h} was not supported"


def test_resampling_sample_sizes(stat_data):
    """Verify bootstrap and permutation resampling iterations meet rigor thresholds."""
    assert stat_data["permutation_resamples"] >= 100000, "Permutations must be >= 100,000"
    assert stat_data["bootstrap_resamples"] >= 10000, "Bootstrap resamples must be >= 10,000"


def test_effect_size_magnitude(stat_data):
    """Verify effect size mean difference per cluster."""
    headline = stat_data["headline_comparison"]
    assert headline["effect_size_mean_diff"] >= 1.0, "Effect size mean difference must be positive and substantial"
    assert headline["a_minus_b_total"] == 60.0, "Total net classification advantage must equal 60 decisions"
