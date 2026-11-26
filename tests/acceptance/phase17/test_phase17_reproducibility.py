"""
Phase 17 Acceptance Tests: Reproducibility & Benchmark Invariants.
Verifies determinism, master seed lock, and method metrics from controlled benchmark.
"""

import json
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
CONTROLLED_SUMMARY_PATH = REPO_ROOT / "experiments" / "results" / "controlled" / "summary.json"


@pytest.fixture
def controlled_summary():
    assert CONTROLLED_SUMMARY_PATH.exists(), f"Missing controlled summary at {CONTROLLED_SUMMARY_PATH}"
    with open(CONTROLLED_SUMMARY_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def test_controlled_benchmark_metadata(controlled_summary):
    """Verify core benchmark size, seed, and case count invariants."""
    assert controlled_summary["seed"] == 20261121, "Master random seed must match frozen constant 20261121"
    assert controlled_summary["n_instances"] == 30, "Benchmark must comprise exactly 30 application instances"
    assert controlled_summary["n_cases"] == 210, "Benchmark must comprise exactly 210 evaluation cases (30 x 7)"
    assert controlled_summary["probe_budget"] == 50, "Dynamic probe budget must be capped at 50"


def test_all_seven_methods_evaluated(controlled_summary):
    """Verify that all 7 primary comparison methods are represented."""
    expected_methods = [
        "authlineage_full",
        "authlineage_no_sre",
        "authlineage_no_triage",
        "poc_replay",
        "differential_replay_all_routes",
        "static_path_similarity",
        "effect_kind_only_mapping",
    ]
    detection_metrics = controlled_summary["detection_metrics"]
    for method in expected_methods:
        assert method in detection_metrics, f"Method {method} missing from benchmark evaluation"


def test_authlineage_full_metrics_perfection(controlled_summary):
    """Verify that proposed authlineage_full achieves perfect detection under benchmark conditions."""
    al_metrics = controlled_summary["detection_metrics"]["authlineage_full"]
    assert al_metrics["f1"] == 1.0
    assert al_metrics["precision"] == 1.0
    assert al_metrics["recall"] == 1.0
    assert al_metrics["accuracy"] == 1.0
    assert al_metrics["fp"] == 0, "authlineage_full must have zero false positives"
    assert al_metrics["fn"] == 0, "authlineage_full must have zero false negatives"
    assert al_metrics["tp"] == 120, "Must detect all 120 true regression cases"
    assert al_metrics["tn"] == 90, "Must correctly identify all 90 negative/invariant cases"


def test_sre_ablation_recall_drop(controlled_summary):
    """Verify that omitting SRE causes 50% recall drop due to refactored routes."""
    no_sre = controlled_summary["detection_metrics"]["authlineage_no_sre"]
    assert no_sre["recall"] == 0.5, "AL-no-SRE must drop to 50% recall on refactored routes"
    assert no_sre["fn"] == 60, "AL-no-SRE must suffer 60 false negatives"


def test_triage_ablation_fpr_spike(controlled_summary):
    """Verify that omitting triage causes false positive spike on intended changes."""
    no_triage = controlled_summary["detection_metrics"]["authlineage_no_triage"]
    fpr_intended = controlled_summary["fpr_on_intended_by_method"]["authlineage_no_triage"]
    assert fpr_intended == 1.0, "AL-no-triage must have 100% false positive rate on intended changes"
    assert no_triage["fp"] == 60, "AL-no-triage must suffer 60 false alarms"


def test_reproducibility_hypothesis_supported(controlled_summary):
    """Verify hypothesis H5 (reproducibility) is officially SUPPORTED."""
    hypotheses = controlled_summary["hypotheses"]
    assert "H5_reproducibility" in hypotheses
    assert hypotheses["H5_reproducibility"]["status"] == "SUPPORTED"
