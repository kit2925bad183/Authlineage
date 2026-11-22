"""Benchmark execution service for controlled research evaluations."""
from __future__ import annotations

import itertools
import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np

from authlineage.benchmark.cases import CATEGORIES, generate
from authlineage.benchmark.methods import METHODS, setup
from authlineage.security.audit import record_audit
from authlineage.storage.db import Database, _utcnow, db

ROOT = Path(__file__).resolve().parent.parent.parent
EXP_DIR = ROOT / "experiments" / "results" / "controlled"


def _confusion(preds: list[bool], truth: list[bool]) -> dict:
    tp = sum(p and t for p, t in zip(preds, truth))
    fp = sum(p and not t for p, t in zip(preds, truth))
    fn = sum((not p) and t for p, t in zip(preds, truth))
    tn = sum((not p) and (not t) for p, t in zip(preds, truth))
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "fpr": round(fpr, 4),
        "f1": round(f1, 4),
    }


def _cluster_bootstrap_f1(rows, rng, B=2000):
    by_seed = {}
    for seed, pred, truth in rows:
        by_seed.setdefault(seed, []).append((pred, truth))
    seeds = list(by_seed)
    vals = []
    for _ in range(B):
        samp = [by_seed[seeds[i]] for i in rng.integers(0, len(seeds), len(seeds))]
        flat = list(itertools.chain.from_iterable(samp))
        c = _confusion([p for p, _ in flat], [t for _, t in flat])
        if c["f1"] == c["f1"]:
            vals.append(c["f1"])
    if not vals:
        return [0.0, 0.0]
    return [round(float(np.percentile(vals, 2.5)), 4), round(float(np.percentile(vals, 97.5)), 4)]


class BenchmarkService:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db

    def list_benchmarks(self) -> List[dict]:
        rows = self.db.fetchall("SELECT * FROM benchmarks ORDER BY created_at DESC;")
        for r in rows:
            r["config"] = json.loads(r.get("config_json") or "{}")
            r["summary"] = json.loads(r.get("summary_json") or "{}")
        return rows

    def get_benchmark(self, bench_id: str) -> Optional[dict]:
        r = self.db.fetchone("SELECT * FROM benchmarks WHERE id = ? OR run_uid = ?;", (bench_id, bench_id))
        if not r:
            return None
        r["config"] = json.loads(r.get("config_json") or "{}")
        r["summary"] = json.loads(r.get("summary_json") or "{}")
        return r

    def get_canonical_results(self) -> Dict[str, Any]:
        """Load the pre-computed canonical research experiment results."""
        summary_path = EXP_DIR / "summary.json"
        per_case_path = EXP_DIR / "per_case.json"
        if not summary_path.exists():
            return {"status": "pending", "message": "Canonical experiment results not generated yet."}

        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        per_case = json.loads(per_case_path.read_text(encoding="utf-8")) if per_case_path.exists() else []

        return {
            "status": "ready",
            "summary": summary,
            "per_case_sample": per_case[:35],
            "total_cases": len(per_case),
        }

    def run_benchmark(self, n_instances: int = 5, seed: int = 20261121, operator: str = "user") -> dict:
        """Run a benchmark evaluation live across all 7 categories and 7 comparison methods."""
        bench_id = f"bench-{uuid.uuid4().hex[:8]}"
        run_uid = f"AL-BENCH-{n_instances}x7-{seed}"
        now = _utcnow()

        cases = generate(n_instances=n_instances)
        rng = np.random.default_rng(seed)

        per_case = []
        for case in cases:
            ctx = setup(case)
            rec = {
                "case_id": case.case_id,
                "category": case.category,
                "seed": case.seed,
                "gt_regression": case.is_regression,
                "gt_triage": case.triage_label,
                "gt_route": case.reg_route,
            }
            for name, fn in METHODS.items():
                p = fn(ctx, case)
                rec[name] = {
                    "reg": p.pred_regression,
                    "triage": p.pred_triage,
                    "route": p.mapped_route,
                    "mapping_outcome": p.mapping_outcome,
                }
            per_case.append(rec)

        # Compute Metrics
        metrics = {}
        truth = [c.is_regression for c in cases]
        for name in METHODS:
            preds = [r[name]["reg"] for r in per_case]
            conf = _confusion(preds, truth)
            rows = [(r["seed"], r[name]["reg"], r["gt_regression"]) for r in per_case]
            conf["f1_ci95"] = _cluster_bootstrap_f1(rows, rng, B=1000)
            metrics[name] = conf

        # Route mapping accuracy
        reg_cases = [r for r in per_case if r["gt_regression"]]
        route_acc = sum(r["AL-full"]["route"] == r["gt_route"] for r in reg_cases) / len(reg_cases) if reg_cases else 0.0

        # Triage accuracy
        triage_acc = sum(r["AL-full"]["triage"] == r["gt_triage"] for r in per_case) / len(per_case) if per_case else 0.0

        # FPR on INTENDED
        intended_cases = [r for r in per_case if r["category"] == "INTENDED"]
        fpr_intended = {}
        for name in METHODS:
            fp_cnt = sum(r[name]["reg"] for r in intended_cases)
            fpr_intended[name] = round(fp_cnt / len(intended_cases), 4) if intended_cases else 0.0

        summary = {
            "n_instances": n_instances,
            "n_cases": len(cases),
            "seed": seed,
            "categories": list(CATEGORIES.keys()),
            "metrics": metrics,
            "route_mapping_accuracy": round(route_acc, 4),
            "triage_4class_accuracy": round(triage_acc, 4),
            "fpr_on_intended_by_method": fpr_intended,
            "per_case": per_case,
        }

        completed_at = _utcnow()
        conn = self.db.get_connection()
        with conn:
            conn.execute(
                """INSERT INTO benchmarks (id, run_uid, config_json, status, n_instances, n_cases, seed, summary_json, created_at, completed_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    bench_id,
                    run_uid,
                    json.dumps({"n_instances": n_instances, "seed": seed, "methods": list(METHODS.keys())}),
                    "completed",
                    n_instances,
                    len(cases),
                    seed,
                    json.dumps(summary),
                    now,
                    completed_at,
                ),
            )

        record_audit(operator, "run_benchmark", "benchmark", bench_id, {"n_instances": n_instances, "cases": len(cases)}, self.db)
        return self.get_benchmark(bench_id)


benchmark_service = BenchmarkService()

