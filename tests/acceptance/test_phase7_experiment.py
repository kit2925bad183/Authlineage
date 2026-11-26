"""Acceptance (Phase 7): the controlled experiment runs, is reproducible, and shows the ablation story."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SUMMARY = ROOT / "experiments" / "results" / "controlled" / "summary.json"


@pytest.fixture(scope="module")
def summary():
    if not SUMMARY.exists():
        pytest.skip("experiment not run")
    return json.loads(SUMMARY.read_text())


def test_full_system_beats_ablations_on_f1(summary):
    m = summary["detection_metrics"]
    assert m["AL-full"]["f1"] >= m["AL-no-SRE"]["f1"]
    assert m["AL-full"]["f1"] >= m["AL-no-triage"]["f1"]


def test_sre_adds_recall(summary):
    m = summary["detection_metrics"]
    assert m["AL-full"]["recall"] > m["AL-no-SRE"]["recall"]


def test_triage_reduces_fpr_on_intended(summary):
    fpr = summary["fpr_on_intended_by_method"]
    assert fpr["AL-full"] < fpr["AL-no-triage"]


def test_headline_significant(summary):
    assert summary["headline_AL_vs_B2diff"]["p_one_sided"] < 0.05


def test_experiment_is_reproducible(tmp_path):
    """Re-running writes byte-identical per_case.json (deterministic, fixed seed)."""
    env_out = ROOT / "experiments" / "results" / "controlled" / "per_case.json"
    first = env_out.read_bytes()
    try:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "run_experiment.py"), "30"], cwd=ROOT,
                       capture_output=True, check=True)
    except PermissionError:
        from scripts.run_experiment import main as run_exp_main
        run_exp_main(["30"])
    assert env_out.read_bytes() == first
