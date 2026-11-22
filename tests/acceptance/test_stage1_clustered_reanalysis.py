"""Acceptance: Phase 4 F7 'Statistics' criterion and Phase 5 section 17 integrity rules."""
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "analyse_clustered.py"
EXP = ROOT / "exp"


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=ROOT, capture_output=True, text=True)


def test_refuses_wrong_hash(tmp_path):
    out = tmp_path / "o"
    r = run("--expected-sha256", "0" * 64, "--out", str(out))
    assert r.returncode == 2 and "hash mismatch" in r.stderr
    assert not out.exists()


def test_refuses_missing_input(tmp_path):
    r = run("--input", str(tmp_path / "nope.csv"), "--out", str(tmp_path / "o"))
    assert r.returncode == 2 and "not found" in r.stderr


def test_refuses_output_into_original_folder():
    r = run("--out", "exp/results", "--B", "50", "--n-perm", "100")
    assert r.returncode == 2 and "original" in r.stderr


def test_small_run_keeps_originals_and_reproduces_original_mcnemar(tmp_path):
    out = tmp_path / "clustered"
    r = run("--out", str(out), "--B", "200", "--n-perm", "2000")
    assert r.returncode == 0, r.stderr
    man = json.loads((out / "manifest.json").read_text())
    assert man["originals_intact_before"] and man["originals_intact_after"]
    assert man["n_clusters"] == 150 and man["n_units"] == 600
    tests = pd.read_csv(out / "clustered_tests.csv")
    orig = json.loads((EXP / "results" / "results.json").read_text())["hypotheses"]
    # Same subsets as the original analysis => identical unit-level McNemar p-values and counts.
    for (_, row), (key, val) in zip(tests.iterrows(), orig.items()):
        assert row["orig_a_only"] == val["a_only"] and row["orig_b_only"] == val["b_only"], key
        assert row["orig_unit_mcnemar_p"] == pytest.approx(val["p"], rel=1e-9), key
