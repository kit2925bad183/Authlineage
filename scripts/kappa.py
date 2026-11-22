#!/usr/bin/env python3
"""Cohen's kappa for two annotators' label files (CSV with columns: case_id,label).

Usage: python scripts/kappa.py a.csv b.csv [--exclude CANNOT_TELL]
Reports n, observed agreement, kappa, per-label counts and the excluded-label rate.
"""
from __future__ import annotations
import argparse, csv, sys
from collections import Counter


def cohen_kappa(a: list[str], b: list[str]) -> float:
    if len(a) != len(b) or not a:
        raise ValueError("need two equally long, non-empty label lists")
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    if pe == 1.0:
        return 1.0 if po == 1.0 else float("nan")
    return (po - pe) / (1 - pe)


def load(path: str) -> dict[str, str]:
    with open(path, newline="") as f:
        return {r["case_id"]: r["label"].strip().upper() for r in csv.DictReader(f)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("a"); ap.add_argument("b")
    ap.add_argument("--exclude", action="append", default=[])
    args = ap.parse_args(argv)
    A, B = load(args.a), load(args.b)
    common = sorted(set(A) & set(B))
    missing = sorted(set(A) ^ set(B))
    excl = {e.upper() for e in args.exclude}
    keep = [c for c in common if A[c] not in excl and B[c] not in excl]
    k = cohen_kappa([A[c] for c in keep], [B[c] for c in keep])
    print(f"cases common={len(common)} used={len(keep)} excluded={len(common)-len(keep)} unmatched={len(missing)}")
    print(f"observed agreement={sum(A[c]==B[c] for c in keep)/len(keep):.3f} kappa={k:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
