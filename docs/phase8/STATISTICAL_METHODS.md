# Phase 8: Statistical Methods & Clustered Inference

## 1. Motivation for Clustered Statistical Analysis

In the controlled benchmark, multiple test cases (up to 7 categories) share the same underlying application instance seed \( s \). Because test cases derived from the same seed share common routing topologies and data models, observations within the same cluster cannot be assumed to be independently and identically distributed (\( i.i.d. \)).

Treating non-independent units as independent leads to artificially deflated standard errors and unearned statistical significance. AuthLineage resolves this by using the **instance seed** as the clustering unit in all inferential procedures.

---

## 2. Cluster Bootstrap Procedure

To estimate 95% confidence intervals for F1 scores and other summary metrics:
1. Identify the set of unique instance clusters \( S = \{s_1, s_2, \dots, s_K\} \) (where \( K = 30 \)).
2. For \( b = 1, \dots, B \) (default \( B = 10,000 \)):
   a. Sample \( K \) clusters with replacement from \( S \) using a fixed PRNG seed (`seed = 20261121`).
   b. Concatenate all cases belonging to the sampled clusters.
   c. Compute the metric \( \theta^{(b)} \) on the pooled resample.
3. Determine the empirical percentile 95% confidence interval:
   \[
   \text{CI}_{95\%} = \left[ \text{Percentile}_{2.5}(\{\theta^{(b)}\}), \text{Percentile}_{97.5}(\{\theta^{(b)}\}) \right]
   \]

---

## 3. Strongest Baseline Pre-Declaration

To prevent "p-hacking" or post-hoc cherry-picking of comparison targets, the strongest baseline is selected via an objective, pre-declared rule:
1. **Primary Criterion**: Highest mean detection F1 score on the binary regression task among all baseline methods:
   \[
   \text{Baseline}^* = \arg\max_{m \in \text{Baselines}} \text{F1}(m)
   \]
2. **Deterministic Tie-Breaker**: Lexicographical order of method identifier string.

In our evaluation on 210 cases:
- `differential_replay_all_routes`: F1 = 0.800
- `effect_kind_only_mapping`: F1 = 0.667
- `poc_replay`: F1 = 0.500
- `static_path_similarity`: F1 = 0.500

`differential_replay_all_routes` is selected as the strongest baseline.

---

## 4. One-Sided Cluster Sign-Flip Permutation Test

### 4.1 Research Hypothesis
- **Null Hypothesis (\( H_0 \))**: Full AuthLineage (`authlineage_full`) performs identically to or worse than the strongest baseline (`differential_replay_all_routes`) at the cluster level.
- **Alternative Hypothesis (\( H_1 \))**: Full AuthLineage achieves strictly superior performance at the cluster level.

### 4.2 Test Statistic
For each cluster \( s \in S \), let \( a_s \) be the number of correct classifications by `authlineage_full` and \( b_s \) be the number of correct classifications by `differential_replay_all_routes`.
Define the paired cluster difference:
\[
d_s = a_s - b_s
\]
The observed test statistic is:
\[
T_{\text{obs}} = \sum_{s: d_s \ne 0} d_s
\]
where \( k \) is the number of discordant (non-zero difference) clusters.

### 4.3 Permutation Distribution & p-value Calculation
Under the null hypothesis of exchangeability, the signs of \( d_s \) are independent Rademacher random variables (\( P(\sigma_s = +1) = P(\sigma_s = -1) = 0.5 \)).
- **Exact Enumeration (\( k \le 20 \))**: Enumerate all \( 2^k \) sign combinations:
  \[
  p = \frac{1}{2^k} \sum_{\sigma \in \{-1, +1\}^k} \mathbb{I}\left( \sum_{s} \sigma_s |d_s| \ge T_{\text{obs}} \right)
  \]
- **Monte Carlo Permutation (\( k > 20 \))**: Draw \( M = 100,000 \) random sign vectors with \((b+1)/(M+1)\) finite-sample correction:
  \[
  p = \frac{\sum_{m=1}^M \mathbb{I}\left( T^{(m)} \ge T_{\text{obs}} \right) + 1}{M + 1}
  \]

### 4.4 Empirical Result
- Clusters: \( K = 30 \), Discordant clusters: \( k = 30 \)
- Observed sum of differences: \( T_{\text{obs}} = +60.0 \) (all 30 clusters strictly favor `authlineage_full`)
- Estimated one-sided p-value:
  \[
  p = \frac{0 + 1}{100,000 + 1} \approx 9.999 \times 10^{-6} < 0.0001
  \]
The null hypothesis is rejected at the \( \alpha = 0.05 \) significance level.

