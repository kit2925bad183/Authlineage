"""Cluster sign-flip test for the controlled experiment (Phase 4 §F5 reused).

Per instance cluster, count how many cases each method got right (prediction == ground truth on the
regression task); test whether AL's per-cluster correctness exceeds the baseline's, with a one-sided
cluster sign-flip permutation test (exact for <=20 non-zero clusters, else Monte Carlo).
"""
from __future__ import annotations

import itertools

import numpy as np


def cluster_signflip(per_case, method_a, method_b, rng, n_mc=100000):
    by_seed = {}
    for c in per_case:
        s = c["seed"]
        by_seed.setdefault(s, [0, 0])
        a_ok = c[method_a]["reg"] == c["gt_regression"]
        b_ok = c[method_b]["reg"] == c["gt_regression"]
        by_seed[s][0] += int(a_ok)
        by_seed[s][1] += int(b_ok)
    diffs = np.array([a - b for a, b in by_seed.values()], float)
    nz = diffs[diffs != 0]
    obs = nz.sum()
    k = len(nz)
    if k == 0:
        return {"clusters": len(by_seed), "nonzero": 0, "a_minus_b_total": float(obs),
                "p_one_sided": 1.0, "method": "degenerate"}
    if k <= 20:
        signs = np.array(list(itertools.product([-1.0, 1.0], repeat=k)))
        stats = signs @ nz
        p = float(np.mean(stats >= obs - 1e-12))
        meth = f"exact (2^{k})"
    else:
        signs = rng.choice([-1.0, 1.0], size=(n_mc, k))
        stats = signs @ nz
        p = float((np.sum(stats >= obs - 1e-12) + 1) / (n_mc + 1))
        meth = f"MC ({n_mc})"
    return {"clusters": len(by_seed), "nonzero": int(k), "a_minus_b_total": float(obs),
            "clusters_favour_a": int((diffs > 0).sum()), "clusters_favour_b": int((diffs < 0).sum()),
            "p_one_sided": p, "method": meth}
