# Phase 8: Results Interpretation & Empirical Findings

## 1. Primary Empirical Findings (210 Cases, 30 Seeds)

The canonical controlled benchmark experiment was executed using seed `20261121` across 210 cases (30 instances \(\times\) 7 categories).

| Method Code | Method Name | Precision | Recall | FPR | F1-Score | 95% Bootstrap CI | FPR on `INTENDED` | Route Mapping |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `authlineage_full` | **AL-full (Full System)** | **1.000** | **1.000** | **0.000** | **1.000** | **[1.000, 1.000]** | **0.0%** | **100.0%** |
| `authlineage_no_sre` | AL-no-SRE (Ablation) | 1.000 | 0.500 | 0.000 | 0.667 | [0.667, 0.667] | 0.0% | 0.0% |
| `authlineage_no_triage`| AL-no-triage (Ablation) | 0.667 | 1.000 | 0.667 | 0.800 | [0.800, 0.800] | 100.0% | 100.0% |
| `poc_replay` | B1-PoC (Replay Baseline) | 0.500 | 0.500 | 0.667 | 0.500 | [0.500, 0.500] | 100.0% | 0.0% |
| `differential_replay`| B2-diff (Brute Force) | 0.667 | 1.000 | 0.667 | 0.800 | [0.800, 0.800] | 100.0% | 0.0% |
| `static_path_sim` | B3-static (Path Similarity)| 0.500 | 0.500 | 0.667 | 0.500 | [0.500, 0.500] | 100.0% | 0.0% |
| `effect_kind_only` | B5-effectkind (Coarse Effect)| 0.600 | 0.750 | 0.667 | 0.667 | [0.667, 0.667] | 100.0% | 0.0% |

---

## 2. Research Hypothesis Evaluations

### Hypothesis 1 (H1: Full System vs. Ablations) — SUPPORTED
- **Statement**: The full system achieves detection F1 greater than or equal to each ablation.
- **Observed**: AL-full F1 is `1.000`, which strictly exceeds both `AL-no-SRE` (F1 = `0.667`) and `AL-no-triage` (F1 = `0.800`).
- **Conclusion**: Combining SRE with policy triage is necessary to simultaneously optimize precision and recall.

### Hypothesis 2 (H2: Contribution of SRE to Recall) — SUPPORTED
- **Statement**: SRE improves regression recall compared with the no-SRE ablation.
- **Observed**: AL-full recall is `1.000`, compared to `0.500` for `AL-no-SRE`.
- **Mechanism**: In `REG_moved` and `REG_bulk` cases, naive path replay looks only at the obsolete pre-release URL path. Because the old endpoint is removed or modified, naive replay concludes that no vulnerability exists. SRE semantic constraint matching discovers the new route handler and restores full recall.

### Hypothesis 3 (H3: Contribution of Triage to Safety) — SUPPORTED
- **Statement**: Policy evolution triage reduces false positives on intended access changes.
- **Observed**: On `INTENDED` policy relaxations, AL-full achieved `0.0%` false alarm rate, while `AL-no-triage` produced `100.0%` false alarms.
- **Mechanism**: The triage engine corroborates relaxations against commit messages, pull request documentation, and test suite modifications. Legitimate feature updates are correctly triaged as `INTENDED_CHANGE` rather than alarming security teams.

### Hypothesis 4 (H4: Statistical Significance vs. Strongest Baseline) — SUPPORTED
- **Statement**: The full system significantly outperforms the strongest baseline on detection F1 under a cluster sign-flip permutation test.
- **Observed**: Paired difference across 30 instance clusters yields \( p = 9.999 \times 10^{-6} < 0.0001 \). All 30 clusters strictly favor AL-full.
- **Conclusion**: The performance advantage of AuthLineage is statistically significant under cluster-level exchangeability.

### Hypothesis 5 (H5: Byte-Identical Reproducibility) — SUPPORTED
- **Statement**: Repeated executions on the fixed master seed produce byte-identical per-case results.
- **Observed**: Verified with `scripts/verify_reproducibility.py`. Baseline SHA-256 and re-execution SHA-256 match perfectly (`02aa83a1b5aef1f6a8f0457ec56a930d5941399be5e27931a84597ae5e4e8407`).

