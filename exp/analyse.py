"""Analysis of the frozen test run: metrics, exact McNemar tests, clustered bootstrap CIs, figures."""
import json, sys
import numpy as np, pandas as pd
from scipy.stats import binomtest
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = pd.read_csv(sys.argv[1]).fillna("")
OUT = sys.argv[2]
M = ["AL-CGT", "AL-STATIC", "AL-SIG", "AL-EXACT", "AL-FLIP", "AL-STATUS", "B1-PoC", "B4-DIFF"]
rng = np.random.default_rng(7)
seeds = d.seed.unique()
groups = {s: d.index[d.seed == s].values for s in seeds}


def metrics(df, m):
    tp = int(((df[m] == 1) & (df.y == 1)).sum()); fn = int(((df[m] == 0) & (df.y == 1)).sum())
    fp = int(((df[m] == 1) & (df.y == 0)).sum()); tn = int(((df[m] == 0) & (df.y == 0)).sum())
    rec = tp / (tp + fn) if tp + fn else np.nan
    prec = tp / (tp + fp) if tp + fp else np.nan
    fpr = fp / (fp + tn) if fp + tn else np.nan
    f1 = 2 * prec * rec / (prec + rec) if prec and rec and not np.isnan(prec) else np.nan
    return dict(TP=tp, FN=fn, FP=fp, TN=tn, recall=rec, precision=prec, FPR=fpr, F1=f1)


def boot(m, key, B=10000):
    vals = []
    for _ in range(B):
        idx = np.concatenate([groups[s] for s in rng.choice(seeds, len(seeds), replace=True)])
        vals.append(metrics(d.loc[idx], m)[key])
    v = np.array(vals, float); v = v[~np.isnan(v)]
    return float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))


def mcnemar(df, a, b, mask, success):
    """One-sided exact McNemar: is method a 'success' more often than b on the masked units?"""
    sa = success(df[a])[mask]; sb = success(df[b])[mask]
    n10 = int((sa & ~sb).sum()); n01 = int((~sa & sb).sum())
    p = binomtest(n10, n10 + n01, 0.5, alternative="greater").pvalue if n10 + n01 else 1.0
    orr = (n10 + 0.5) / (n01 + 0.5)
    return dict(a_only=n10, b_only=n01, p=p, OR=orr)


res = {"n_units": len(d), "n_instances": int(len(seeds)), "n_pos": int(d.y.sum()), "n_neg": int((d.y == 0).sum()),
       "gt_agreement": float((d.y == d.y_exhaustive).mean()), "synth_ok_rate": float(d.groupby("seed").synth_ok.first().mean()),
       "methods": {}}
for m in M:
    r = metrics(d, m)
    r["recall_CI"] = boot(m, "recall"); r["FPR_CI"] = boot(m, "FPR"); r["precision_CI"] = boot(m, "precision")
    r["cost_mean"] = float(d["cost_" + m].mean()); r["cost_median"] = float(d["cost_" + m].median())
    r["unverifiable"] = int(d["unver_" + m].sum())
    res["methods"][m] = r

pos, neg = (d.y == 1).values, (d.y == 0).values
var = d.op.isin(["O2", "O3", "O5", "O7"]).values & pos
hyp = {
    "H1 recall AL-CGT > B1-PoC": mcnemar(d, "AL-CGT", "B1-PoC", pos, lambda s: s.values == 1),
    "H2 recall AL-CGT > AL-EXACT on O2/O3/O5/O7": mcnemar(d, "AL-CGT", "AL-EXACT", var, lambda s: s.values == 1),
    "H3 FPR AL-CGT < B4-DIFF": mcnemar(d, "AL-CGT", "B4-DIFF", neg, lambda s: s.values == 0),
    "H4 recall AL-CGT > AL-STATIC": mcnemar(d, "AL-CGT", "AL-STATIC", pos, lambda s: s.values == 1),
}
ps = sorted(hyp.items(), key=lambda kv: kv[1]["p"])
for i, (k, v) in enumerate(ps):  # Holm-Bonferroni
    v["p_holm"] = min(1.0, max(v["p"] * (len(ps) - i), max([hyp[x]["p_holm"] for x, _ in ps[:i]] or [0])))
    v["reject_H0"] = v["p_holm"] < 0.05
res["hypotheses"] = hyp

# exploratory breakdowns
per_op = {}
for op in sorted(d.op[d.y == 1].unique()):
    sub = d[(d.y == 1) & (d.op == op)]
    per_op[op] = {"n": int(len(sub)), **{m: float(sub[m].mean()) for m in M}}
res["recall_by_operator"] = per_op
per_fix = {}
for fx in sorted(d.fix.unique()):
    sub = d[d.fix == fx]
    per_fix[fx] = {m: metrics(sub, m) for m in ["AL-CGT", "B1-PoC", "B4-DIFF"]}
res["by_fix"] = per_fix
neg_rel = d[(d.y == 0) & (d.intended_relaxed == 1)]; neg_norel = d[(d.y == 0) & (d.intended_relaxed == 0)]
res["fpr_split_relaxation"] = {m: {"relaxed_n": int(len(neg_rel)), "relaxed_FPR": float(neg_rel[m].mean()),
                                   "other_n": int(len(neg_norel)), "other_FPR": float(neg_norel[m].mean())} for m in M}
latency = []
for s, g in d.groupby("seed"):
    if g.y.sum() == 0: continue
    first_true = g[g.y == 1].release.min()
    for m in ["AL-CGT", "B1-PoC", "B4-DIFF"]:
        det = g[(g[m] == 1) & (g.release >= first_true)].release
        latency.append(dict(method=m, latency=(det.min() - first_true) if len(det) else None))
lat = pd.DataFrame(latency)
res["latency"] = {m: {"detected_at_first_regressed_release": float((lat[lat.method == m].latency == 0).mean()),
                      "never_detected": float(lat[lat.method == m].latency.isna().mean())} for m in lat.method.unique()}
json.dump(res, open(f"{OUT}/results.json", "w"), indent=2, default=float)

# ---------------- figures (only measured data)
plt.rcParams.update({"font.family": "serif", "font.size": 8})
names = {"AL-CGT": "AuthLineage\n(CGT)", "AL-STATIC": "A-static", "AL-SIG": "A2 sig.", "AL-EXACT": "A1 exact",
         "AL-FLIP": "A1b flip", "AL-STATUS": "A3 status", "B1-PoC": "B1 PoC", "B4-DIFF": "B4 diff"}
fig, ax = plt.subplots(1, 2, figsize=(7.0, 2.4))
for i, key in enumerate(["recall", "FPR"]):
    vals = [res["methods"][m][key] for m in M]
    ci = [res["methods"][m][key + "_CI"] for m in M]
    err = np.array([[v - c[0] for v, c in zip(vals, ci)], [c[1] - v for v, c in zip(vals, ci)]])
    cols = ["#1F497D" if m == "AL-CGT" else ("#8a8a8a" if m.startswith("B") else "#b9c7da") for m in M]
    ax[i].bar(range(len(M)), vals, yerr=err, color=cols, capsize=2, edgecolor="black", linewidth=0.4)
    ax[i].set_xticks(range(len(M))); ax[i].set_xticklabels([names[m] for m in M], rotation=55, ha="right", fontsize=6.5)
    ax[i].set_ylabel("Recall" if key == "recall" else "False-positive rate"); ax[i].set_ylim(0, 1.05)
    ax[i].grid(axis="y", lw=0.3, alpha=0.6)
plt.tight_layout(); plt.savefig(f"{OUT}/fig10_results.pdf"); plt.savefig(f"{OUT}/fig10_results.png", dpi=300)

ops = list(per_op)
fig, ax = plt.subplots(figsize=(7.0, 2.2))
show = ["AL-CGT", "AL-STATIC", "AL-SIG", "AL-EXACT", "B1-PoC", "B4-DIFF"]
w = 0.13
for i, m in enumerate(show):
    ax.bar(np.arange(len(ops)) + (i - 2.5) * w, [per_op[o][m] for o in ops], w, label=names[m].replace("\n", " "),
           color=["#1F497D", "#6f8fb8", "#b9c7da", "#dde5ef", "#8a8a8a", "#cfcfcf"][i], edgecolor="black", linewidth=0.3)
ax.set_xticks(range(len(ops))); ax.set_xticklabels([f"{o}\n(n={per_op[o]['n']})" for o in ops])
ax.set_ylabel("Recall"); ax.set_ylim(0, 1.05); ax.legend(ncol=6, fontsize=6, loc="upper center", bbox_to_anchor=(0.5, 1.22), frameon=False)
ax.grid(axis="y", lw=0.3, alpha=0.6)
plt.tight_layout(); plt.savefig(f"{OUT}/fig11_operators.pdf"); plt.savefig(f"{OUT}/fig11_operators.png", dpi=300)
print(json.dumps({k: res[k] for k in ["n_units", "n_pos", "n_neg", "gt_agreement", "synth_ok_rate"]}))
for m in M:
    r = res["methods"][m]
    print(f"{m:10s} rec={r['recall']:.3f} {tuple(round(x,3) for x in r['recall_CI'])} prec={r['precision']:.3f} "
          f"FPR={r['FPR']:.3f} {tuple(round(x,3) for x in r['FPR_CI'])} F1={r['F1']:.3f} cost={r['cost_mean']:.0f} unver={r['unverifiable']}")
for k, v in hyp.items(): print(k, v)
print(json.dumps(per_op, indent=0))
print(json.dumps(res["fpr_split_relaxation"]["AL-CGT"]), json.dumps(res["fpr_split_relaxation"]["B4-DIFF"]))
print(json.dumps(res["latency"]))
