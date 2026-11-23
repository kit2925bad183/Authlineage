#!/usr/bin/env python3
"""Cluster-aware re-analysis of the AuthLineage synthetic pilot (Phase 4 spec, section F5.1)
and Phase 8 Controlled Benchmark Evaluation.

What it does
------------
1. Pilot Mode (default): Re-tests the four pre-registered pilot hypotheses using the application
   chain as the independent cluster (Holm-Bonferroni, sign-flip permutation, GEE logistic sensitivity).
2. Controlled Mode (--input-dir): Runs Phase 8 clustered statistical analysis, generates publication
   figures via Matplotlib, computes cluster bootstrap 95% CIs, and performs the headline sign-flip test.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import platform
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

import numpy as np
import pandas as pd
import scipy
from scipy.stats import binomtest, norm

EXPECTED_SHA256 = "d92459fd9e506bf6bb15cc5ab5d10b7b40d1cdc6bf662fa8b548ad88a7f108f2"
EXACT_LIMIT = 20  # enumerate all 2^k sign flips when k <= 20


# --------------------------------------------------------------------------- helpers
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_originals(exp_dir: Path, manifest: Path) -> list[str]:
    """Return list of files whose hash differs from the recorded original (empty = all intact)."""
    bad = []
    for line in manifest.read_text().splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(maxsplit=1)
        rel = rel.lstrip("*")
        p = exp_dir / rel
        if not p.exists() or sha256_file(p) != digest:
            bad.append(rel)
    return bad


def holm(pvals: list[float]) -> list[float]:
    """Holm-Bonferroni adjusted p-values (step-down, monotone)."""
    m = len(pvals)
    order = np.argsort(pvals)
    adj = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj


def sign_flip_pvalue(d: np.ndarray, rng: np.random.Generator, n_mc: int) -> tuple[float, str, int]:
    """One-sided (greater) paired permutation p-value for sum(d) under sign flips of cluster diffs.

    Returns (p, method, n_nonzero)."""
    d = np.asarray(d, float)
    nz = d[d != 0]
    k = len(nz)
    obs = nz.sum()
    if k == 0:
        return 1.0, "degenerate (no discordant clusters)", 0
    if k <= EXACT_LIMIT:
        signs = np.array(list(itertools.product([-1.0, 1.0], repeat=k)))
        stats = signs @ nz
        p = float(np.mean(stats >= obs - 1e-12))
        return p, f"exact (2^{k} flips)", k
    signs = rng.choice([-1.0, 1.0], size=(n_mc, k))
    stats = signs @ nz
    b = int(np.sum(stats >= obs - 1e-12))
    return (b + 1) / (n_mc + 1), f"Monte Carlo ({n_mc} flips, (b+1)/(B+1))", k


@dataclass
class Hyp:
    hid: str
    label: str
    a: str
    b: str
    mask: Callable[[pd.DataFrame], np.ndarray]
    success_value: int  # 1 = detection counts as success (recall), 0 = no alarm counts (1-FPR)
    rate_name: str      # what is reported: "recall" or "FPR"


HYPS = [
    Hyp("P-H1", "recall AL-CGT > B1-PoC", "AL-CGT", "B1-PoC",
        lambda d: (d.y == 1).values, 1, "recall"),
    Hyp("P-H2", "recall AL-CGT > AL-EXACT on O2/O3/O5/O7", "AL-CGT", "AL-EXACT",
        lambda d: (d.op.isin(["O2", "O3", "O5", "O7"]) & (d.y == 1)).values, 1, "recall"),
    Hyp("P-H3", "FPR AL-CGT < B4-DIFF", "AL-CGT", "B4-DIFF",
        lambda d: (d.y == 0).values, 0, "FPR"),
    Hyp("P-H4", "recall AL-CGT > AL-STATIC", "AL-CGT", "AL-STATIC",
        lambda d: (d.y == 1).values, 1, "recall"),
]


def cluster_table(d: pd.DataFrame, h: Hyp) -> pd.DataFrame:
    """Per-chain counts on the hypothesis' units: n units, successes of A and B, alarms of A and B."""
    m = h.mask(d)
    sub = d.loc[m, ["seed", h.a, h.b]].copy()
    sub["sa"] = (sub[h.a] == h.success_value).astype(int)
    sub["sb"] = (sub[h.b] == h.success_value).astype(int)
    sub["ya"] = (sub[h.a] == 1).astype(int)  # alarm / detection indicator, used for the reported rate
    sub["yb"] = (sub[h.b] == 1).astype(int)
    g = sub.groupby("seed").agg(n=("sa", "size"), sa=("sa", "sum"), sb=("sb", "sum"),
                                ya=("ya", "sum"), yb=("yb", "sum"))
    return g


def rates(g: pd.DataFrame) -> tuple[float, float]:
    n = g.n.sum()
    return g.ya.sum() / n, g.yb.sum() / n


def bootstrap(g: pd.DataFrame, B: int, rng: np.random.Generator) -> np.ndarray:
    """Cluster bootstrap over chains. Returns array (B, 4): rate_a, rate_b, diff (success scale), ratio."""
    arr = g[["n", "ya", "yb", "sa", "sb"]].to_numpy(float)
    k = len(arr)
    idx = rng.integers(0, k, size=(B, k))
    sums = arr[idx].sum(axis=1)  # (B, 5)
    n = sums[:, 0]
    ra, rb = sums[:, 1] / n, sums[:, 2] / n
    diff = (sums[:, 3] - sums[:, 4]) / n  # success-rate difference A - B (>0 favours A)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = ra / rb
    return np.column_stack([ra, rb, diff, ratio])


def bca_interval(g: pd.DataFrame, boot_vals: np.ndarray, stat: Callable[[np.ndarray], float],
                 alpha: float = 0.05) -> tuple[float, float]:
    """BCa interval with cluster-level jackknife acceleration."""
    arr = g[["n", "ya", "yb", "sa", "sb"]].to_numpy(float)
    theta = stat(arr.sum(axis=0))
    bv = boot_vals[np.isfinite(boot_vals)]
    prop = np.mean(bv < theta)
    if prop in (0.0, 1.0):
        return float("nan"), float("nan")
    z0 = norm.ppf(prop)
    total = arr.sum(axis=0)
    jack = np.array([stat(total - arr[i]) for i in range(len(arr))])
    jack = jack[np.isfinite(jack)]
    jm = jack.mean()
    num = np.sum((jm - jack) ** 3)
    den = 6.0 * (np.sum((jm - jack) ** 2) ** 1.5)
    a = num / den if den > 0 else 0.0
    zs = norm.ppf([alpha / 2, 1 - alpha / 2])
    adj = norm.cdf(z0 + (z0 + zs) / (1 - a * (z0 + zs)))
    lo, hi = np.percentile(bv, 100 * adj)
    return float(lo), float(hi)


def gee_sensitivity(d: pd.DataFrame, h: Hyp) -> dict:
    """GEE logistic: success ~ method_A, exchangeable correlation, cluster = chain."""
    try:
        import statsmodels.api as sm
        import statsmodels.formula.api as smf
    except ImportError:  # pragma: no cover
        return {"status": "NOT RUN (statsmodels missing)"}
    m = h.mask(d)
    sub = d.loc[m]
    rows = []
    for meth, flag in ((h.a, 1), (h.b, 0)):
        rows.append(pd.DataFrame({"seed": sub.seed.values,
                                  "success": (sub[meth] == h.success_value).astype(int).values,
                                  "method_a": flag}))
    long = pd.concat(rows, ignore_index=True)
    try:
        model = smf.gee("success ~ method_a", groups="seed", data=long,
                        family=sm.families.Binomial(), cov_struct=sm.cov_struct.Exchangeable())
        res = model.fit()
        coef = float(res.params["method_a"]); se = float(res.bse["method_a"])
        z = coef / se if se > 0 else float("nan")
        p_one = float(1 - norm.cdf(z)) if np.isfinite(z) else float("nan")
        return {"status": "OK", "log_odds_ratio": coef, "robust_se": se, "z": z,
                "p_one_sided": p_one, "converged": bool(getattr(res, "converged", True))}
    except Exception as e:  # report, never hide
        return {"status": f"FAILED: {type(e).__name__}: {e}"}


def original_mcnemar(d: pd.DataFrame, h: Hyp) -> dict:
    """Recompute the ORIGINAL unit-level exact McNemar (for a reproduction check only)."""
    m = h.mask(d)
    sa = (d.loc[m, h.a] == h.success_value).values
    sb = (d.loc[m, h.b] == h.success_value).values
    n10 = int((sa & ~sb).sum()); n01 = int((~sa & sb).sum())
    p = binomtest(n10, n10 + n01, 0.5, alternative="greater").pvalue if n10 + n01 else 1.0
    return {"a_only": n10, "b_only": n01, "p": float(p)}


# --------------------------------------------------------------------------- Phase 4/5 main runner
def run(args: argparse.Namespace) -> int:
    inp = Path(args.input)
    out = Path(args.out)
    exp_dir = Path(args.exp_dir)
    manifest_path = exp_dir / "PILOT_ORIGINALS.sha256"

    if not inp.exists():
        print(f"STOP: input file not found: {inp}", file=sys.stderr)
        return 2
    digest = sha256_file(inp)
    if digest != args.expected_sha256:
        print(f"STOP: input hash mismatch.\n  expected {args.expected_sha256}\n  found    {digest}",
              file=sys.stderr)
        return 2
    if not manifest_path.exists():
        print(f"STOP: originals manifest missing: {manifest_path}", file=sys.stderr)
        return 2
    bad = verify_originals(exp_dir, manifest_path)
    if bad:
        print(f"STOP: original pilot files changed before run: {bad}", file=sys.stderr)
        return 2
    out_resolved = out.resolve()
    for line in manifest_path.read_text().splitlines():  # never write onto an original file
        if line.strip():
            orig = (exp_dir / line.split(maxsplit=1)[1].lstrip("*")).resolve()
            if orig.parent == out_resolved:
                print("STOP: output folder contains original files", file=sys.stderr)
                return 2
    out.mkdir(parents=True, exist_ok=True)

    d = pd.read_csv(inp)
    rng = np.random.default_rng(args.seed)
    summary_rows, test_rows, details = [], [], {}

    for h in HYPS:
        g = cluster_table(d, h)
        ra, rb = rates(g)
        bv = bootstrap(g, args.B, rng)
        ci = {name: (float(np.nanpercentile(bv[:, j], 2.5)), float(np.nanpercentile(bv[:, j], 97.5)))
              for j, name in enumerate(["rate_a", "rate_b", "succ_diff", "ratio"])}
        bca = bca_interval(g, bv[:, 2], lambda s: (s[3] - s[4]) / s[0])
        dc = (g.sa - g.sb).to_numpy()
        p_perm, method, k = sign_flip_pvalue(dc, rng, args.n_perm)
        orig = original_mcnemar(d, h)
        gee = gee_sensitivity(d, h)
        diff = float((g.sa.sum() - g.sb.sum()) / g.n.sum())
        ratio = ra / rb if rb > 0 else float("inf")
        summary_rows.append({
            "hypothesis": h.hid, "label": h.label, "metric": h.rate_name,
            "units": int(g.n.sum()), "clusters_with_units": int(len(g)),
            "method_A": h.a, "A_rate": ra, "A_CI_low": ci["rate_a"][0], "A_CI_high": ci["rate_a"][1],
            "method_B": h.b, "B_rate": rb, "B_CI_low": ci["rate_b"][0], "B_CI_high": ci["rate_b"][1],
        })
        test_rows.append({
            "hypothesis": h.hid, "label": h.label,
            "success_rate_diff_A_minus_B": diff,
            "diff_CI_low_percentile": ci["succ_diff"][0], "diff_CI_high_percentile": ci["succ_diff"][1],
            "diff_CI_low_BCa": bca[0], "diff_CI_high_BCa": bca[1],
            f"{h.rate_name}_ratio_A_over_B": ratio,
            "ratio_CI_low": ci["ratio"][0], "ratio_CI_high": ci["ratio"][1],
            "discordant_chains_favour_A": int((dc > 0).sum()),
            "discordant_chains_favour_B": int((dc < 0).sum()),
            "p_cluster_perm_one_sided": p_perm, "perm_method": method,
            "orig_unit_mcnemar_p": orig["p"], "orig_a_only": orig["a_only"], "orig_b_only": orig["b_only"],
            "gee_status": gee.get("status"), "gee_log_odds_ratio": gee.get("log_odds_ratio"),
            "gee_robust_se": gee.get("robust_se"), "gee_p_one_sided": gee.get("p_one_sided"),
        })
        details[h.hid] = {"nonzero_clusters": k, "gee": gee}

    adj = holm([r["p_cluster_perm_one_sided"] for r in test_rows])
    for r, p in zip(test_rows, adj):
        r["p_holm"] = p
        r["reject_H0_at_0.05"] = bool(p < 0.05)

    pd.DataFrame(summary_rows).to_csv(out / "clustered_summary.csv", index=False)
    pd.DataFrame(test_rows).to_csv(out / "clustered_tests.csv", index=False)
    (out / "bootstrap_seed.txt").write_text(f"{args.seed}\n")

    bad_after = verify_originals(exp_dir, manifest_path)
    manifest = {
        "script": "scripts/analyse_clustered.py",
        "script_sha256": sha256_file(Path(__file__)),
        "input": str(inp), "input_sha256": digest,
        "cluster_column": "seed", "n_clusters": int(d.seed.nunique()), "n_units": int(len(d)),
        "bootstrap_B": args.B, "n_perm_mc": args.n_perm, "seed": args.seed, "exact_limit": EXACT_LIMIT,
        "python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
        "scipy": scipy.__version__,
        "statsmodels": __import__("statsmodels").__version__ if "statsmodels" in sys.modules else None,
        "originals_intact_before": True, "originals_intact_after": not bad_after,
        "details": details,
        "outputs": {p.name: sha256_file(p) for p in sorted(out.glob("*.csv")) + [out / "bootstrap_seed.txt"]},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str))
    if bad_after:
        print(f"ERROR: original files changed during run: {bad_after}", file=sys.stderr)
        return 3
    print(pd.DataFrame(test_rows)[["hypothesis", "success_rate_diff_A_minus_B", "diff_CI_low_percentile",
                                   "diff_CI_high_percentile", "p_cluster_perm_one_sided", "p_holm",
                                   "orig_unit_mcnemar_p"]].to_string(index=False))
    return 0


# --------------------------------------------------------------------------- Phase 8 Controlled Evaluation
def run_controlled_analysis(
    input_dir_str: str,
    out_dir_str: Optional[str] = None,
    boot_b: int = 10000,
    perm_p: int = 100000,
    seed: int = 20261121,
) -> int:
    """Executes Phase 8 clustered statistical analysis, publication figures, and hypothesis checks."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ROOT = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(ROOT))

    from authlineage.benchmark.metrics import (
        compute_binary_metrics,
        compute_fpr_on_intended,
        compute_route_mapping_metrics,
        compute_triage_metrics,
        normalize_triage_label,
    )
    from scripts.run_experiment import (
        cluster_bootstrap_f1,
        cluster_sign_flip_test,
        evaluate_hypotheses,
        select_strongest_baseline,
        write_csv_tables,
    )

    in_dir = Path(input_dir_str)
    out_dir = Path(out_dir_str) if out_dir_str and out_dir_str != "exp/results/clustered" else in_dir
    per_case_path = in_dir / "per_case.json"

    if not per_case_path.exists():
        print(f"Error: {per_case_path} does not exist.", file=sys.stderr)
        return 1

    per_case = json.loads(per_case_path.read_text(encoding="utf-8"))
    print(f"Phase 8 Controlled Analysis: Loaded {len(per_case)} cases from {per_case_path}")

    methods = [
        "authlineage_full",
        "authlineage_no_sre",
        "authlineage_no_triage",
        "poc_replay",
        "differential_replay_all_routes",
        "static_path_similarity",
        "effect_kind_only_mapping",
    ]

    rng_boot = np.random.default_rng(seed)
    metrics: dict[str, Any] = {}
    route_metrics: dict[str, Any] = {}
    triage_metrics: dict[str, Any] = {}
    fpr_intended: dict[str, float] = {}

    for m in methods:
        preds = [c[m]["reg"] for c in per_case]
        truth = [c["gt_regression"] for c in per_case]
        rows = [(c["seed"], c[m]["reg"], c["gt_regression"]) for c in per_case]
        ci95 = cluster_bootstrap_f1(rows, rng_boot, B=boot_b)

        bin_m = compute_binary_metrics(preds, truth, f1_ci95=ci95)
        metrics[m] = bin_m.to_dict()

        rm = compute_route_mapping_metrics(per_case, method_name=m)
        route_metrics[m] = rm.to_dict()

        tm = compute_triage_metrics(per_case, method_name=m)
        triage_metrics[m] = tm.to_dict()

        f_int = compute_fpr_on_intended(per_case, method_name=m)
        fpr_intended[m] = f_int.fpr_on_intended

    best_baseline_method, best_baseline_f1 = select_strongest_baseline(metrics)

    rng_perm = np.random.default_rng(seed)
    headline_stat = cluster_sign_flip_test(
        per_case,
        method_a="authlineage_full",
        method_b=best_baseline_method,
        rng=rng_perm,
        n_mc=perm_p,
    )
    headline_stat["strongest_baseline_selected"] = best_baseline_method
    headline_stat["selection_criterion"] = "Highest mean detection F1 with alphabetical tie-breaking"

    hypotheses = evaluate_hypotheses(metrics, fpr_intended, headline_stat)

    # Write CSV tables
    write_csv_tables(out_dir, metrics, triage_metrics, route_metrics, fpr_intended)

    # Generate Figures
    fig_dir = out_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    method_labels = {
        "authlineage_full": "AL-full\n(Full)",
        "authlineage_no_sre": "AL-no-SRE\n(Ablation)",
        "authlineage_no_triage": "AL-no-triage\n(Ablation)",
        "poc_replay": "B1-PoC\n(Replay)",
        "differential_replay_all_routes": "B2-diff\n(All)",
        "static_path_similarity": "B3-static\n(Path)",
        "effect_kind_only_mapping": "B5-effectkind\n(Coarse)",
    }
    labels = [method_labels.get(m, m) for m in methods]
    precisions = [metrics[m]["precision"] for m in methods]
    recalls = [metrics[m]["recall"] for m in methods]
    f1s = [metrics[m]["f1"] for m in methods]

    # Figure 1: Detection performance
    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=300)
    x = np.arange(len(methods))
    width = 0.25
    f1_err_low = [max(0.0, metrics[m]["f1"] - metrics[m].get("f1_ci95", [metrics[m]["f1"]])[0]) for m in methods]
    f1_err_high = [max(0.0, metrics[m].get("f1_ci95", [0, metrics[m]["f1"]])[1] - metrics[m]["f1"]) for m in methods]

    ax.bar(x - width, precisions, width, label="Precision", color="#0284c7", alpha=0.9)
    ax.bar(x, recalls, width, label="Recall", color="#8b5cf6", alpha=0.9)
    ax.bar(x + width, f1s, width, yerr=[f1_err_low, f1_err_high], capsize=3, label="F1-Score (95% CI)", color="#059669", alpha=0.9)
    ax.set_ylabel("Score (0.0 to 1.0)", fontsize=11, fontweight="bold")
    ax.set_title("Detection Performance Across 7 Methods (N=210 cases, 30 seeds)", fontsize=12, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylim(0.0, 1.15)
    ax.legend(loc="upper right", fontsize=9)
    plt.tight_layout()
    plt.savefig(fig_dir / "detection_performance.png", dpi=300)
    plt.close(fig)

    # Figure 2: Intended change FPR
    fig, ax = plt.subplots(figsize=(9, 5), dpi=300)
    fpr_vals = [fpr_intended.get(m, 0.0) for m in methods]
    colors = ["#10b981" if val == 0.0 else "#ef4444" for val in fpr_vals]
    ax.bar(x, fpr_vals, width=0.55, color=colors, alpha=0.88)
    ax.set_ylabel("False Positive Rate on Intended Changes", fontsize=11, fontweight="bold")
    ax.set_title("Safety on Legitimate Evolution: FPR on INTENDED Changes (Lower is better)", fontsize=11, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylim(0.0, 1.15)
    ax.axhline(0.0, color="#10b981", linestyle="--", linewidth=1.2, label="Ideal Safety (0% False Alarms)")
    ax.legend(loc="upper left", fontsize=9)
    plt.tight_layout()
    plt.savefig(fig_dir / "intended_change_fpr.png", dpi=300)
    plt.close(fig)

    # Figure 3: Full system confusion matrix
    fig, ax = plt.subplots(figsize=(6.5, 5.5), dpi=300)
    classes = ["ACCIDENTAL_REGRESSION", "INTENDED_CHANGE", "UNCERTAIN", "NO_RELAXATION"]
    short_classes = ["REGRESSION", "INTENDED", "UNCERTAIN", "NO_RELAX"]
    matrix = np.zeros((len(classes), len(classes)), dtype=int)
    for r in per_case:
        gt = normalize_triage_label(r.get("gt_triage"))
        pred = normalize_triage_label(r.get("authlineage_full", {}).get("triage"))
        if gt in classes and pred in classes:
            matrix[classes.index(gt), classes.index(pred)] += 1
    cax = ax.matshow(matrix, cmap="Blues", alpha=0.85)
    fig.colorbar(cax)
    ax.set_xticks(range(len(classes)))
    ax.set_yticks(range(len(classes)))
    ax.set_xticklabels(short_classes, fontsize=9, rotation=20, ha="left")
    ax.set_yticklabels(short_classes, fontsize=9)
    ax.set_xlabel("Predicted Triage Outcome", fontsize=10, fontweight="bold")
    ax.set_ylabel("Ground Truth Class", fontsize=10, fontweight="bold")
    ax.set_title("AuthLineage Full System: 4-Class Policy Triage Confusion Matrix", fontsize=11, fontweight="bold", pad=16)
    for i in range(len(classes)):
        for j in range(len(classes)):
            val = matrix[i, j]
            color = "white" if val > matrix.max() / 2 else "black"
            ax.text(j, i, str(val), ha="center", va="center", color=color, fontweight="bold", fontsize=11)
    plt.tight_layout()
    plt.savefig(fig_dir / "confusion_matrix_full.png", dpi=300)
    plt.close(fig)

    # Save statistical tests
    stat_file = out_dir / "statistical_tests.json"
    stat_file.write_text(
        json.dumps(
            {
                "headline_comparison": headline_stat,
                "strongest_baseline": best_baseline_method,
                "bootstrap_resamples": boot_b,
                "permutation_resamples": perm_p,
                "hypotheses": hypotheses,
            },
            indent=2,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Publication figures and {stat_file} successfully generated.")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", default="exp/test_results.csv")
    ap.add_argument("-i", "--input-dir", default=None, help="Phase 8 controlled benchmark input directory")
    ap.add_argument("--exp-dir", default="exp")
    ap.add_argument("--out", default="exp/results/clustered")
    ap.add_argument("--expected-sha256", default=EXPECTED_SHA256)
    ap.add_argument("--B", type=int, default=10_000, help="cluster bootstrap resamples")
    ap.add_argument("--n-perm", type=int, default=100_000, help="Monte-Carlo sign flips when k > 20")
    ap.add_argument("--seed", type=int, default=20261121)
    args = ap.parse_args(argv)

    if args.input_dir:
        return run_controlled_analysis(args.input_dir, args.out, args.B, args.n_perm, args.seed)
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
