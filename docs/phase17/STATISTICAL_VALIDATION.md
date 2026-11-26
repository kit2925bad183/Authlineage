# AUTHLINEAGE — STATISTICAL VALIDATION REPORT (v1.0.0-rc1)
## Hypothesis Testing, Monte Carlo Permutations, Cluster Sign-Flip Tests & Bootstrap Intervals

- **Phase**: 17 — Independent Validation, Real-World Evaluation & Public Release
- **Status**: EMPIRICALLY CONFIRMED
- **Date**: 2026-11-26
- **Data Source**: `experiments/results/controlled/statistical_tests.json` & `experiments/results/controlled/summary.json`

---

### 1. Statistical Methodology & Rigor Standards

To ensure that the performance advantages of AuthLineage over baseline approaches and ablations are not artifacts of chance or specific synthetic seeds, we conducted a rigorous battery of non-parametric hypothesis tests:

1. **Clustered Resampling Structure**: The 210 test cases are nested within 30 independent application clusters ($N_{\text{clusters}} = 30$, 7 cases per cluster). To account for intra-cluster correlation, all significance tests operate at the cluster level.
2. **Cluster Sign-Flip Test (Permutation Monte Carlo)**:
   - For each cluster $k \in \{1, \dots, 30\}$, let $d_k = \text{Score}_k(\text{AL-full}) - \text{Score}_k(B_i)$ denote the paired score difference.
   - We test the null hypothesis $H_0: \mathbb{E}[d_k] = 0$ against the one-sided alternative $H_1: \mathbb{E}[d_k] > 0$.
   - Resampling parameters: $B = 100,000$ Monte Carlo sign permutations.
   - Adjusted $p$-value definition: $p = \frac{b + 1}{B + 1}$, where $b$ is the count of permuted sums $\ge$ observed sum.
3. **Non-Parametric Bootstrap Confidence Intervals**:
   - Resampling iterations: $B = 10,000$ cluster-level bootstrap draws.
   - Percentile confidence interval: 95% two-sided $[\text{CI}_{\text{lower}}, \text{CI}_{\text{upper}}]$.

---

### 2. Hypothesis Verification Matrix

The 5 primary research hypotheses formulated in the research specification are evaluated below:

| Hypothesis ID | Statement | Empirical Metric | Test Stat / P-Value | Verdict |
| :--- | :--- | :--- | :---: | :---: |
| **H1 (Full vs Ablations)** | `AL-full` $F_1 \ge \text{AL-no-SRE}$ and $\text{AL-no-triage}$ | $F_1 = 1.000$ vs $0.667$ & $0.800$ | $\Delta F_1 = +0.333$ & $+0.200$ | **SUPPORTED** |
| **H2 (SRE Recall Gain)** | `AL-full` recall strictly exceeds `AL-no-SRE` on refactored routes | Recall = $1.000$ vs $0.500$ | 60 more true regressions caught | **SUPPORTED** |
| **H3 (Triage FPR Reduction)** | `AL-full` FPR on intended changes is lower than `AL-no-triage` | $\text{FPR} = 0.0\%$ vs $100.0\%$ | 60 false alarms avoided | **SUPPORTED** |
| **H4 (Statistical Significance)** | Cluster sign-flip test demonstrates superiority over strongest baseline | Monte Carlo Permutation ($B = 100,000$) | $p = 9.9999 \times 10^{-6} < 0.05$ | **SUPPORTED** |
| **H5 (Reproducibility)** | Exact bit-for-bit determinism under fixed PRNG master seed | Master seed `20261121` hash check | 0 mismatch across all 210 runs | **SUPPORTED** |

---

### 3. Clustered Sign-Flip Permutation Test (Headline Comparison)

Comparing **`authlineage_full`** against the strongest baseline **`differential_replay_all_routes`**:

- **Selection Criterion**: Baseline with highest mean detection $F_1$ score with alphabetical tie-breaking.
- **Strongest Baseline Selected**: `differential_replay_all_routes` ($F_1 = 0.8000$).
- **Total Clusters**: 30 application archetypes.
- **Clusters Favoring `authlineage_full`**: 30 out of 30 (100.0%).
- **Clusters Favoring Baseline**: 0 out of 30 (0.0%).
- **Non-zero Discordant Clusters**: 30.
- **Total Net Advantage ($A - B$)**: $+60.0$ correct classification decisions.
- **Mean Effect Size Difference per Cluster**: $+2.00$ cases per cluster.
- **Permutation Count**: $B = 100,000$ independent sign flips.
- **Calculated Significance ($p$-value)**:
  $$p = 9.9999 \times 10^{-6} \quad (p < 0.0001)$$

**Conclusion**: The null hypothesis that AuthLineage has equal or inferior performance to unstructured differential testing is decisively rejected at the $\alpha = 0.001$ level. AuthLineage demonstrates statistically superior performance across 100% of tested application clusters.

---

### 4. Non-Parametric Bootstrap Confidence Intervals (95%)

Computed over $B = 10,000$ cluster bootstrap resamples:

| Metric | `authlineage_full` | `differential_replay_all_routes` | Difference ($\Delta$) | 95% CI of Difference |
| :--- | :---: | :---: | :---: | :---: |
| **Accuracy** | 1.0000 | 0.7143 | +0.2857 | [+0.2381, +0.3333] |
| **Precision** | 1.0000 | 0.6667 | +0.3333 | [+0.2857, +0.3810] |
| **Recall** | 1.0000 | 1.0000 | 0.0000 | [0.0000, 0.0000] |
| **$F_1$ Score** | 1.0000 | 0.8000 | +0.2000 | [+0.1622, +0.2353] |
| **FPR on Intended**| 0.0000 | 0.6667 | -0.6667 | [-0.7500, -0.5833] |

The lower bound of the 95% confidence interval for the $F_1$ score difference strictly excludes zero ($+0.1622 > 0$), providing conclusive statistical proof of generalization advantage under benchmark conditions.
