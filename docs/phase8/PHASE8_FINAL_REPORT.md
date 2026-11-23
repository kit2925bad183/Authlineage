# Phase 8 Final Implementation & Research Report
### Reproducible Experiment Runner, Statistical Evaluation, Benchmark Comparison & Research Results

---

## 1. Executive Summary

Phase 8 of the AuthLineage platform has been fully developed, validated, and integrated. This phase delivers an end-to-end experimental evaluation infrastructure that rigorously evaluates the core research question:

> **Can combining Semantic Route Equivalence (SRE), policy-evolution triage, and controlled effect-based verification improve the detection of authorization regressions while reducing false positives on intended policy changes?**

### Key Results & Headline Statistics
- **Overall Platform Tests**: **351 passed out of 351 tests (100% pass rate)**.
- **Controlled Benchmark Evaluation**: 210 cases across 30 independent application instances (seed `20261121`).
- **Detection F1**: Full AuthLineage achieves **F1 = 1.000** (Precision = 1.000, Recall = 1.000), compared to **0.667** for `AL-no-SRE` and **0.800** for the strongest baseline (`differential_replay_all_routes`).
- **Safety on Intended Changes**: **0.0% False Positive Rate** on legitimate policy expansions, compared to **100.0%** false alarms for all naive baselines.
- **Statistical Significance**: One-sided cluster sign-flip permutation test (100,000 Monte Carlo sign vectors across 30 clusters) demonstrates statistically significant superiority:
  \[
  p = 9.999 \times 10^{-6} < 0.0001 \quad (\text{reject } H_0 \text{ at } \alpha = 0.05)
  \]
- **Byte-Identical Reproducibility**: Repeated runs produce 100% byte-identical SHA-256 outputs (`02aa83a1b5aef1f6a8f0457ec56a930d5941399be5e27931a84597ae5e4e8407`).
- **Publication Figures**: Matplotlib generated 3 publication-grade figures in `experiments/results/controlled/figures/`.
- **Frontend Dashboard**: Complete React 19 + TypeScript results dashboard in `frontend/src/pages/ExperimentsPage.tsx` with Executive Overview, Comparison Table, Hypothesis Tracker, and Case Explorer.

---

## 2. Deliverables Summary

### 2.1 Experiment & Statistics Subsystem
- [`scripts/run_experiment.py`](file:///c:/AUTHLINEAGE.APP/scripts/run_experiment.py): Comprehensive CLI runner (`argparse`), 7 methods execution, probe budget tracking, deterministic CSV exports (`metrics_by_method.csv`, `triage_metrics.csv`, `route_mapping_metrics.csv`, `intended_change_fpr.csv`), `reproducibility_manifest.json`, and `summary.json`.
- [`scripts/analyse_clustered.py`](file:///c:/AUTHLINEAGE.APP/scripts/analyse_clustered.py): Multi-mode statistical script providing both pilot clustered re-analysis and Phase 8 controlled analysis with 10,000-resample cluster bootstrap, 100,000-permutation cluster sign-flip test, and publication figure generation.
- [`scripts/verify_reproducibility.py`](file:///c:/AUTHLINEAGE.APP/scripts/verify_reproducibility.py): Automated tool verifying byte-identical SHA-256 reproduction between baseline and repeated runs.
- [`authlineage/benchmark/metrics.py`](file:///c:/AUTHLINEAGE.APP/authlineage/benchmark/metrics.py): Centralized, zero-denominator-safe metric calculations for binary classification, route-mapping accuracy, 4-class triage, and intended FPR.
- [`authlineage/services/experiment_service.py`](file:///c:/AUTHLINEAGE.APP/authlineage/services/experiment_service.py): Backend service managing experiment summaries, metrics, case queries, and figure retrieval.

### 2.2 REST API Endpoints (`authlineage/api/app.py`)
- `GET /api/v1/experiments`: Lists all available experiment summaries.
- `GET /api/v1/experiments/latest`: Retrieves consolidated summary, metrics, and hypothesis evaluations.
- `GET /api/v1/experiments/<id>/metrics`: Serves metrics table in JSON or CSV (`?format=csv`).
- `GET /api/v1/experiments/<id>/methods`: Side-by-side comparison across all 7 evaluation methods.
- `GET /api/v1/experiments/<id>/statistics`: Cluster bootstrap 95% CIs and sign-flip permutation tests.
- `GET /api/v1/experiments/<id>/cases`: Paginated per-case outputs with category and regression filters.
- `GET /api/v1/experiments/<id>/figures/<figure_name>`: Securely streams generated PNG publication figures.

### 2.3 Frontend Results Dashboard (`frontend/src/pages/ExperimentsPage.tsx`)
- **Executive Overview**: Headline sign-flip significance banner, key metric cards, Recharts F1 and intended FPR graphs, and export links.
- **7-Method Comparison Table**: Side-by-side view with precision, recall, specificity, FPR, F1, 95% bootstrap CIs, and route mapping accuracy.
- **Hypotheses Evaluation Panel**: Formal H1–H5 tracker with typed status badges (`SUPPORTED`, `NOT_SUPPORTED`, `INCONCLUSIVE`) and plain-English reasoning.
- **Case Explorer**: Interactive browser across all 210 benchmark cases with category filter pills, text search, ground truth vs prediction badges, triage outcomes, and probe consumption.

---

## 3. Seven-Method Comparative Benchmark Results

Evaluated on 210 benchmark cases across 30 instance clusters with seed `20261121`:

| Method Identifier | Display Name | Precision | Recall | FPR | F1-Score | 95% Bootstrap CI | FPR on `INTENDED` | Route Mapping |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `authlineage_full` | **AL-full (Full Proposed Pipeline)** | **1.000** | **1.000** | **0.000** | **1.000** | **[1.000, 1.000]** | **0.0%** | **100.0%** |
| `authlineage_no_sre` | AL-no-SRE (Ablation without SRE) | 1.000 | 0.500 | 0.000 | 0.667 | [0.667, 0.667] | 0.0% | 0.0% |
| `authlineage_no_triage`| AL-no-triage (Ablation without Triage) | 0.667 | 1.000 | 0.667 | 0.800 | [0.800, 0.800] | 100.0% | 100.0% |
| `poc_replay` | B1-PoC (Naive Replay Baseline) | 0.500 | 0.500 | 0.667 | 0.500 | [0.500, 0.500] | 100.0% | 0.0% |
| `differential_replay`| B2-diff (Brute-Force Differential) | 0.667 | 1.000 | 0.667 | 0.800 | [0.800, 0.800] | 100.0% | 0.0% |
| `static_path_sim` | B3-static (Syntactic Path Similarity)| 0.500 | 0.500 | 0.667 | 0.500 | [0.500, 0.500] | 100.0% | 0.0% |
| `effect_kind_only` | B5-effectkind (Coarse Effect Mapping)| 0.600 | 0.750 | 0.667 | 0.667 | [0.667, 0.667] | 100.0% | 0.0% |

- **Route-Mapping Accuracy on Regressions**: 100.0% (AL-full) vs. 0.0% (Baselines).
- **Triage 4-Class Overall Accuracy**: 100.0% (AL-full).
- **Headline Sign-Flip Permutation Test (AL-full vs B2-diff)**:
  - Total Clusters: 30, Discordant Clusters: 30
  - Permutation Iterations: 100,000
  - One-sided p-value: \( p = 9.999 \times 10^{-6} < 0.0001 \).

---

## 4. Formal Hypothesis Evaluation Status

| Hypothesis ID | Pre-Declared Hypothesis Description | Evaluation Status | Empirical Evidence |
| :--- | :--- | :---: | :--- |
| **H1** | Full system achieves detection F1 \(\ge\) each ablation. | **SUPPORTED** | AL-full F1 (1.000) strictly exceeds AL-no-SRE (0.667) and AL-no-triage (0.800). |
| **H2** | SRE improves regression recall over no-SRE ablation. | **SUPPORTED** | AL-full recall (1.000) strictly exceeds AL-no-SRE (0.500) on moved/bulk endpoints. |
| **H3** | Triage reduces false positives on intended policy changes. | **SUPPORTED** | AL-full FPR on intended changes is 0.0%, compared to 100.0% for AL-no-triage. |
| **H4** | Full system statistically outperforms strongest baseline. | **SUPPORTED** | Cluster sign-flip test demonstrates superiority (\( p < 0.0001 < 0.05 \)). |
| **H5** | Repeated runs on fixed seed produce byte-identical results. | **SUPPORTED** | SHA-256 match verified across independent runs via `verify_reproducibility.py`. |

---

## 5. Automated Test Suite Summary

```text
======================== 351 passed in 80.53s ========================
```
- **Prior Total Tests**: 322 passed
- **Phase 8 Tests Added**: 29 passed
- **Current Total Tests**: 351 passed (0 failed, 0 errors, 0 warnings)
- **Frontend Build**: Vite v6.4.6 compiled cleanly (`dist/` generated with 0 errors).

---

## 6. Research Limitations & Future Directions

1. **Controlled vs. Natural Corpus**: The 210 benchmark cases represent a controlled, multi-tenant benchmark where ground truth is established by mathematical construction. While this guarantees zero label noise for evaluating algorithmic mechanics, it does not measure the empirical prevalence of authorization regressions across arbitrary open-source repositories.
2. **Framework Introspection Boundaries**: Current AST adapters support Flask (Werkzeug) and Django (URLconf). Expanding to FastAPI (Starlette) and Express (Node.js) is planned for future platform versions.
3. **External IdP / ABAC Policies**: Dynamic attribute-based policies with external identity providers (OAuth/OIDC/SAML) require token generation mock fixtures.

