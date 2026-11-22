# Statistical analysis — controlled evaluation (Phase 7.6)

**Clustering.** 30 independent instance clusters; cases within a cluster share the app substrate and are
correlated. All inference is cluster-aware.

**Confidence intervals.** F1 per method via cluster bootstrap (B = 10,000 resamples of clusters,
percentile 95% CI), seed 20261121.

**Headline test.** AL-full vs the strongest-recall baseline (B2-diff): per cluster, count cases each
method classifies correctly on the regression task; one-sided cluster sign-flip permutation test on the
per-cluster differences (Monte Carlo, 100,000 flips; p bounded below by 1/100,001).

**Result (from `summary.json`).** AL-full beats B2-diff on per-cluster correctness in 30/30 clusters
(total difference +60), p ≈ 1.0e-5. F1: AL-full 1.000 [1.000, 1.000]; the CI is degenerate because the
controlled benchmark is deterministic and AL-full is correct on every case by design — this is a
*demonstration of designed behaviour*, not a measurement of real-world accuracy, and is reported as such.

**Limitations.** (1) Because labels are known by construction and the system is deterministic, several
CIs collapse to a point; this reflects the controlled design, not statistical strength. (2) No
multiple-comparison correction is needed for a single headline test; the ablation comparisons are
descriptive. (3) These statistics say nothing about real-world performance. The separate pilot
re-analysis (`scripts/analyse_clustered.py`, ERRATA E-1) applies the same cluster-aware machinery to the
original synthetic pilot.
