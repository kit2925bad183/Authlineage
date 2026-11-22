# Results summary — controlled evaluation (Phase 7)

All numbers from `experiments/results/controlled/summary.json`. Controlled/semi-synthetic; not a
real-world claim.

## Detection (regression vs not), 210 cases, 30 clusters

| Method | Precision | Recall | FPR | F1 [95% CI] | FPR on INTENDED |
|---|---|---|---|---|---|
| AL-full | 1.000 | 1.000 | 0.000 | 1.000 [1.000, 1.000] | 0.000 |
| AL-no-SRE | 1.000 | 0.500 | 0.000 | 0.667 [0.667, 0.667] | 0.000 |
| AL-no-triage | 0.667 | 1.000 | 0.667 | 0.800 [0.800, 0.800] | 1.000 |
| B1-PoC replay | 0.500 | 0.500 | 0.667 | 0.500 | 1.000 |
| B2-differential | 0.667 | 1.000 | 0.667 | 0.800 | 1.000 |
| B3-static path | 0.500 | 0.500 | 0.667 | 0.500 | 1.000 |
| B5-effect-kind | 0.600 | 0.750 | 0.667 | 0.667 | 1.000 |

Route-mapping accuracy on regression cases: **1.000**. Triage 4-class accuracy: **1.000**.
Headline AL-full vs B2-diff: 30/30 clusters favour AL-full, p ≈ 1.0e-5.

## What each comparison shows

- **SRE is necessary (RQ2):** removing it drops recall 1.00 → 0.50 (misses moved + bulk regressions).
  B1/B3 (no behavioural mapping) likewise miss them.
- **Triage is necessary (RQ3):** removing it raises FPR on intended changes 0.00 → 1.00. Every baseline
  without intent reasoning false-alarms on all intended changes.
- **AL-full** is the only method that both finds the moved/bulk regressions and stays silent on intended
  changes — on this controlled benchmark.

## Honest interpretation

These are results on a benchmark we designed, with labels known by construction, run by a deterministic
system. They demonstrate the algorithms work as intended and that both novel components contribute. They
are **not** evidence of real-world effectiveness, prevalence, or accuracy. A natural real-world study
(human-annotated, multi-framework) is required for those claims and is future work.
