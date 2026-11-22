# ERRATA — AuthLineage

This file records corrections to previously reported results. Original files are never modified;
the pilot's own errata remain in `exp/ERRATA.md`.

## E-1 (2026-11-21): pilot p-values assumed independent units

**What was wrong.** The manuscript's pilot hypothesis tests (Table "Pre-registered hypothesis tests")
used exact one-sided McNemar tests over 600 evaluation units, treating them as independent. The units
come from 150 synthetic application chains (4 correlated units each), so those p-values are too small.

**What was done.** `scripts/analyse_clustered.py` (Phase 4 spec F5.1) re-tests the same four
hypotheses on the same subsets, with the chain (`seed`) as the independent cluster:
cluster sign-flip permutation tests (exact for P-H2, P-H3; 100,000 Monte-Carlo flips for P-H1, P-H4,
whose p-values are therefore bounded below by 1/100,001), Holm–Bonferroni across the four tests,
cluster-bootstrap CIs (B = 10,000, seed 20261121), BCa sensitivity CIs and a GEE sensitivity model.
The script first verifies the input hash
`d92459fd9e506bf6bb15cc5ab5d10b7b40d1cdc6bf662fa8b548ad88a7f108f2` (`exp/test_results.csv`; this file
was produced after the original checksum freeze and is therefore not listed in
`exp/FROZEN_CHECKSUMS.txt`) and checks all 15 original pilot files against `exp/PILOT_ORIGINALS.sha256`
before and after the run.

**Result (outputs in `exp/results/clustered/`).**

| Hypothesis | Original unit-level McNemar p (Holm) | Cluster permutation p (Holm) | Discordant chains A/B |
|---|---|---|---|
| P-H1 recall AL-CGT > B1-PoC | 7.0e-46 | 4.0e-05 (MC floor) | 81 / 0 |
| P-H2 recall AL-CGT > AL-EXACT (O2/O3/O5/O7) | 9.3e-10 | 4.9e-04 (exact) | 12 / 0 |
| P-H3 FPR AL-CGT < B4-DIFF | 2.4e-07 | 9.8e-04 (exact) | 10 / 0 |
| P-H4 recall AL-CGT > AL-STATIC | 3.6e-10 | 4.0e-05 (MC floor) | 31 / 3 |

All four null hypotheses are still rejected at 0.05, but the evidence is far less extreme than
reported. The point estimates (recall, FPR) and their CIs were already instance-clustered in the
original analysis and do not change. These remain results on **synthetic** applications only.

**Manuscript action (later phase).** Report the cluster-aware p-values as primary, mark the original
values as superseded, and keep them in the supplement. Original files remain unchanged:
`exp/results/results.json`, `exp/test_results.csv`, `exp/dev_results.csv`, figures.
