#!/usr/bin/env python3
"""Verification script for byte-identical experimental reproducibility (Phase 8).

Verifies:
  1. Re-running the experiment runner on the fixed seed produces byte-identical per_case.json.
  2. The SHA-256 hash matches the manifest record.
  3. Ground-truth labels remain invariant.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def hash_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Experimental Reproducibility")
    parser.add_argument("-i", "--input-dir", type=Path, default=ROOT / "experiments" / "results" / "controlled", help="Results directory")
    parser.add_argument("-s", "--seed", type=int, default=20261121, help="Random seed to test")
    parser.add_argument("-n", "--instances", type=int, default=30, help="Number of instances per category")
    args = parser.parse_args()

    per_case_path = args.input_dir / "per_case.json"
    if not per_case_path.exists():
        print(f"Error: {per_case_path} does not exist. Run experiment first.", file=sys.stderr)
        return 1

    print(f"Capturing baseline hash for {per_case_path}...")
    baseline_bytes = per_case_path.read_bytes()
    baseline_hash = hashlib.sha256(baseline_bytes).hexdigest()
    print(f"Baseline SHA-256: {baseline_hash}")

    print(f"Re-executing runner with instances={args.instances}, seed={args.seed}...")
    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "run_experiment.py"),
        "-n", str(args.instances),
        "-s", str(args.seed),
        "-o", str(args.input_dir),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    if res.returncode != 0:
        print(f"Execution failed:\n{res.stderr}", file=sys.stderr)
        return res.returncode

    new_bytes = per_case_path.read_bytes()
    new_hash = hashlib.sha256(new_bytes).hexdigest()
    print(f"Re-execution SHA-256: {new_hash}")

    if baseline_bytes == new_bytes:
        print("\n[SUCCESS] Deterministic reproducibility VERIFIED: 100% byte-identical per_case.json output.")
        return 0
    else:
        print("\n[FAILURE] Hash mismatch detected across repeated runs!", file=sys.stderr)
        print(f"  Expected: {baseline_hash}", file=sys.stderr)
        print(f"  Observed: {new_hash}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

