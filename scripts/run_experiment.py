#!/usr/bin/env python3
"""M10 — reproducible experiment runner for the controlled AUTHLINEAGE-Bench (Phase 7).

Runs every method over every case, records per-case predictions, computes detection metrics per method
(precision/recall/FPR/F1 on the regression-vs-not task, clustered by instance seed), route-mapping
accuracy and 4-class triage accuracy for the full system, plus a cluster bootstrap CI and a cluster
sign-flip test for the headline comparison (AL-full vs the strongest baseline). All results are written
to experiments/results/controlled/. Deterministic given the seed.

This is a CONTROLLED / SEMI-SYNTHETIC evaluation: labels are known by construction. It demonstrates the
implemented algorithms behave as designed and that each component is necessary (ablations). It is NOT a
claim about real-world prevalence or accuracy — that requires the natural benchmark (PENDING human
annotation and dataset permissions).
"""
from __future__ import annotations

import itertools
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from authlineage.benchmark.cases import generate
from authlineage.benchmark.methods import METHODS, setup

OUT = ROOT / "experiments" / "results" / "controlled"
N_INSTANCES = int(sys.argv[1]) if len(sys.argv) > 1 else 30
SEED = 20261121
BOOT = 10000


def confusion(preds: list[bool], truth: list[bool]) -> dict:
    tp = sum(p and t for p, t in zip(preds, truth))
    fp = sum(p and not t for p, t in zip(preds, truth))
    fn = sum((not p) and t for p, t in zip(preds, truth))
    tn = sum((not p) and (not t) for p, t in zip(preds, truth))
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    fpr = fp / (fp + tn) if fp + tn else float("nan")
    f1 = 2 * prec * rec / (prec + rec) if prec == prec and rec == rec and (prec + rec) else float("nan")
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": prec, "recall": rec, "fpr": fpr, "f1": f1}


def cluster_bootstrap_f1(rows, method, rng, B=BOOT):
    """Bootstrap F1 over instance clusters. rows: list of (seed, pred, truth)."""
    by_seed = {}
    for seed, pred, truth in rows:
        by_seed.setdefault(seed, []).append((pred, truth))
    seeds = list(by_seed)
    vals = []
    for _ in range(B):
        samp = [by_seed[seeds[i]] for i in rng.integers(0, len(seeds), len(seeds))]
        flat = list(itertools.chain.from_iterable(samp))
        c = confusion([p for p, _ in flat], [t for _, t in flat])
        if c["f1"] == c["f1"]:
            vals.append(c["f1"])
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))) if vals else (float("nan"), float("nan"))


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cases = generate(n_instances=N_INSTANCES)
    rng = np.random.default_rng(SEED)

    per_case = []
    for case in cases:
        ctx = setup(case)
        rec = {"case_id": case.case_id, "category": case.category, "seed": case.seed,
               "gt_regression": case.is_regression, "gt_triage": case.triage_label, "gt_route": case.reg_route}
        for name, fn in METHODS.items():
            p = fn(ctx, case)
            rec[name] = {"reg": p.pred_regression, "triage": p.pred_triage, "route": p.mapped_route,
                         "mapping_outcome": p.mapping_outcome}
        per_case.append(rec)

    # detection metrics per method
    metrics = {}
    for name in METHODS:
        preds = [c[name]["reg"] for c in per_case]
        truth = [c["gt_regression"] for c in per_case]
        m = confusion(preds, truth)
        rows = [(c["seed"], c[name]["reg"], c["gt_regression"]) for c in per_case]
        m["f1_ci95"] = cluster_bootstrap_f1(rows, name, np.random.default_rng(SEED))
        metrics[name] = m

    # route-mapping accuracy (full system): on regression cases, did it map to the gt route?
    def norm(r):
        import re
        return re.sub(r"\{[^}]+\}", "{id}", r) if r else r
    reg_cases = [c for c in per_case if c["gt_regression"]]
    mapped_correct = sum(norm(c["AL-full"]["route"]) == norm(c["gt_route"]) for c in reg_cases
                         if c["gt_route"] and "{id}" not in (c["gt_route"] or "") or True)
    route_acc = sum(1 for c in reg_cases if norm(c["AL-full"]["route"]) == norm(c["gt_route"])) / len(reg_cases)

    # triage 4-class accuracy (where gt triage is one of the 4 real labels / NO_RELAXATION)
    triage_rows = [(c["gt_triage"], c["AL-full"]["triage"]) for c in per_case]
    triage_acc = sum(g == p for g, p in triage_rows) / len(triage_rows)
    # FPR specifically on INTENDED cases (the metric triage exists to improve)
    intended = [c for c in per_case if c["category"] == "INTENDED"]
    fpr_intended = {name: sum(c[name]["reg"] for c in intended) / len(intended) for name in METHODS}

    # headline cluster sign-flip test: AL-full vs best baseline on F1 is awkward; use per-cluster
    # correctness-count difference on the full detection task (AL-full vs B2-diff, the strongest recall baseline).
    import scripts_stats_helper as H  # noqa
    headline = H.cluster_signflip(per_case, "AL-full", "B2-diff", np.random.default_rng(SEED))

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "n_instances": N_INSTANCES, "n_cases": len(cases), "categories": sorted({c.category for c in cases}),
        "seed": SEED, "bootstrap_B": BOOT,
        "detection_metrics": metrics,
        "route_mapping_accuracy_on_regressions": route_acc,
        "triage_4class_accuracy": triage_acc,
        "fpr_on_intended_by_method": fpr_intended,
        "headline_AL_vs_B2diff": headline,
        "env": {"python": platform.python_version(), "numpy": np.__version__,
                "tool_commit": subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                                              capture_output=True, text=True).stdout.strip()},
    }
    (OUT / "per_case.json").write_text(json.dumps(per_case, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8", newline="\n")

    # console
    print(f"n_cases={len(cases)} ({N_INSTANCES} instances x {len(summary['categories'])} categories)")
    print(f"{'method':14} {'prec':>6} {'rec':>6} {'fpr':>6} {'f1':>6}  f1_CI95")
    for name, m in metrics.items():
        print(f"{name:14} {m['precision']:6.3f} {m['recall']:6.3f} {m['fpr']:6.3f} {m['f1']:6.3f}  "
              f"[{m['f1_ci95'][0]:.3f},{m['f1_ci95'][1]:.3f}]")
    print(f"\nroute-mapping accuracy (regressions): {route_acc:.3f}")
    print(f"triage 4-class accuracy: {triage_acc:.3f}")
    print(f"FPR on INTENDED: " + ", ".join(f"{k}={v:.2f}" for k, v in fpr_intended.items()))
    print(f"headline AL-full vs B2-diff: {headline}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
