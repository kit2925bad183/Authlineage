# Phase 8: Initial Codebase Audit & Gap Analysis

**Date**: 2026-11-22  
**Author**: AuthLineage Senior Research & Engineering Team  
**Scope**: Pre-implementation audit of Phase 2–7 deliverables in preparation for Phase 8 (Reproducible Experiment Runner, Statistical Evaluation, Benchmark Comparison & Research Results).

---

## 1. Executive Summary

A comprehensive inspection of the AuthLineage repository was conducted across domain models, framework adapters, execution engines, effect oracles, Semantic Route Equivalence (SRE), Policy Evolution Triage, Regression Localization, Content-Addressed Storage, and existing benchmark scripts.

All **322 automated platform tests** are passing with 100% success. The core algorithms for the 7 evaluation methods, the 7 benchmark categories, and the shared effect oracle are operational. However, several critical gaps and inconsistencies were identified in the existing experiment runner scripts, statistical tooling, API endpoints, and frontend visualization that must be resolved to meet Phase 8 specifications.

---

## 2. Inventory of Existing Phase 2–7 Components

| Component / Subsystem | Path / Modules | Functional Status | Audit Findings |
| :--- | :--- | :--- | :--- |
| **Domain Models & Provenance** | `authlineage/core/` | **Complete** | Deterministic SHA-256 JSON hashing, typed principals, route inventory, release models. |
| **Framework Adapters** | `authlineage/adapters/` | **Complete** | URL map introspection for Flask/Werkzeug (`routes_from_werkzeug_map`) and Django URLconf. |
| **Execution Engine & Safety** | `authlineage/execution/` | **Complete** | `InProcessTarget` with snapshot/restore; loopback host guard enforces zero egress to public networks. |
| **Effect Oracle & SqlCheck** | `authlineage/oracle/` | **Complete** | Independent Canary disclosure, SQL mutation diffing, typed classifications (`EFFECT_MUTATION`, `EFFECT_CANARY_LEAK`, `NO_EFFECT`, `ERROR`). |
| **Witness Generation** | `authlineage/witness/` | **Complete** | Flip-set construction using legitimate authorized principals to establish baseline invariants. |
| **Semantic Route Equivalence** | `authlineage/sre/` | **Complete** | Multi-attribute equivalence checks ($e_1$ method, $e_2$ resource binding, $e_5$ effect kind, $e_6$ state transition, $e_4$ schema similarity). |
| **Policy Evolution Triage** | `authlineage/triage/` | **Complete** | Deterministic decision tree rules (R1–R5) evaluating commit intent, tests, and documentation. Non-probabilistic. |
| **Regression Localization** | `authlineage/localization/` | **Complete** | Logarithmic bisection with strict `AMBIGUOUS_RANGE` reporting across unbuildable intervals. |
| **Content-Addressed Storage** | `authlineage/storage/` | **Complete** | Prefix-sharded JSON store with canonicalization, secret masking, tamper detection, and SQLite persistence. |
| **Controlled Benchmark** | `authlineage/benchmark/` | **Complete** | 7 categories (`REG_direct`, `REG_moved`, `REG_bulk`, `REG_archived`, `INTENDED`, `NOCHANGE`, `UNCERTAIN`), isolated PRNG state derivation, manifest serializer. |

---

## 3. Existing Experiment Scripts & Audit Findings

### 3.1 `scripts/run_experiment.py`
- **Current State**:
  - Accepts a positional `N_INSTANCES` argument (`sys.argv[1]`).
  - Hardcodes seed (`20261121`) and bootstrap iterations (`10000`).
  - Runs all methods and writes `summary.json` and `per_case.json` to `experiments/results/controlled/`.
- **Gaps Identified**:
  - Missing structured CLI arguments (`argparse`) for `--manifest`, `--instances`, `--seed`, `--methods`, `--budget`, `--output-dir`, `--reproducible`, `--validate-only`.
  - Does not generate the required CSV files (`metrics_by_method.csv`, `triage_metrics.csv`, `route_mapping_metrics.csv`, `intended_change_fpr.csv`).
  - Does not generate `reproducibility_manifest.json` separating runtime environment metadata from deterministic case outputs.
  - Does not record explicit failure reasons or abstentions on a per-case basis.
  - Method identifiers are duplicated between legacy names (`AL-full`, `AL-no-SRE`, etc.) and standard identifiers (`authlineage_full`, `authlineage_no_sre`, etc.).

### 3.2 `scripts/analyse_clustered.py`
- **Current State**:
  - Contains code from an earlier 600-unit pilot reading a static pilot CSV and checking a hardcoded SHA-256 (`EXPECTED_SHA256 = "d92459fd9e..."`).
- **Gaps Identified**:
  - Completely detached from the current Phase 7/8 controlled benchmark data format (`per_case.json` / `summary.json`).
  - Must be overhauled to load the Phase 8 experiment outputs, compute cluster-bootstrap 95% CIs across all 7 methods, perform the one-sided cluster sign-flip permutation test for `authlineage_full` vs. the strongest baseline, evaluate H1–H5, generate `statistical_tests.json`, and output publication-grade figures via Matplotlib.

### 3.3 `scripts/scripts_stats_helper.py`
- **Current State**: Implements `cluster_signflip` with exact enumeration for \( k \le 20 \) and Monte Carlo for \( k > 20 \).
- **Gaps Identified**: Uses correctness count instead of the formal F1 difference at the cluster level, and needs explicit tie-breaking and effect size metrics.

---

## 4. Benchmark Ground Truth & Method Isolation Audit

1. **Ground-Truth Independence**:
   - `authlineage/benchmark/ground_truth.py` constructs ground truth declaratively based on category definitions.
   - Evaluated methods in `authlineage/benchmark/methods.py` receive only `(target, witness, candidate_routes, commit_info)`.
   - **Verification**: No method accesses `case.ground_truth` or `case.is_regression` during execution. Ground-truth isolation is fully respected.
2. **Uniform Probe Budget**:
   - `ProbeCounter` tracks probes with a hard limit of `MAX_PROBE_BUDGET = 50`.
   - Replay baselines respect the probe budget.
3. **Ablation Integrity**:
   - `authlineage_no_sre` strictly replaces SRE with naive original-route replay.
   - `authlineage_no_triage` strictly bypasses triage rules and flags all observed relaxations as regressions.

---

## 5. Backend API & Frontend Audit

1. **REST API (`authlineage/api/app.py`)**:
   - Currently includes `/api/v1/benchmark/*` and legacy `/api/experiments/results`.
   - **Missing Endpoints**: Missing standardized Phase 8 REST endpoints:
     - `GET /api/v1/experiments`
     - `GET /api/v1/experiments/latest`
     - `GET /api/v1/experiments/<id>`
     - `GET /api/v1/experiments/<id>/metrics`
     - `GET /api/v1/experiments/<id>/methods`
     - `GET /api/v1/experiments/<id>/statistics`
     - `GET /api/v1/experiments/<id>/cases`
     - `GET /api/v1/experiments/<id>/figures/<filename>`
2. **Frontend (`frontend/src/pages/ExperimentsPage.tsx`)**:
   - Currently displays Recharts bar charts for F1, Precision, Recall, and Intended FPR.
   - **Missing Capabilities**:
     - No detailed H1–H5 hypothesis validation cards with explicit `SUPPORTED` / `NOT_SUPPORTED` / `INCONCLUSIVE` statuses.
     - No Case Explorer tab to inspect individual benchmark cases, oracle observations, predictions, and probe usage.
     - No export controls for CSV metric tables, raw per-case JSON, or statistical reports.
     - Statistical test section lacks detailed cluster breakdown, tie-breaking rule display, and bootstrap confidence intervals table.

---

## 6. Action Plan for Phase 8

1. **Statistical & Metric Engine**:
   - Build a shared, robust metrics computation module (`authlineage/benchmark/metrics.py`) with zero-denominator safety, balanced accuracy, 4-class triage metrics, route-mapping metrics, and FPR on intended changes.
2. **Overhaul `scripts/run_experiment.py`**:
   - Add full `argparse` CLI, execute all 7 methods, apply probe budget, write `per_case.json`, `summary.json`, all 4 CSV metric tables, and `reproducibility_manifest.json`.
3. **Re-implement `scripts/analyse_clustered.py`**:
   - Cluster bootstrap (10,000 resamples), strongest-baseline selection, one-sided cluster sign-flip test, Matplotlib publication figures.
4. **API Integration**:
   - Implement `/api/v1/experiments/*` in `authlineage/api/app.py`.
5. **Frontend Enhancement**:
   - Upgrade `ExperimentsPage.tsx` with H1–H5 evaluation, Case Explorer, statistical analysis, and artifact export.
6. **Testing & Verification**:
   - Write comprehensive unit and acceptance tests for metrics, statistics, runner, fairness, and API endpoints.
   - Execute full platform test suite (must remain 100% passing).

