# Phase 7: Controlled Benchmark Specification

## 1. Research Objectives & Motivation

Evaluating authorization regression detection requires a benchmark where:
1. Ground truth is **known by construction**, not predicted by an ML model or biased heuristic.
2. The benchmark covers distinct, realistic architectural patterns where authorization checks fail or evolve.
3. Every baseline and ablation operates under identical information constraints and uniform execution budgets.

AuthLineage-Bench Controlled Suite meets these criteria with **7 structured categories**.

---

## 2. The 7 Benchmark Categories

| Category Code | Semantic Meaning | Ground Truth Regression | Expected Triage Outcome | Structural Pattern |
| :--- | :--- | :---: | :---: | :--- |
| `REG_direct` | Direct check deletion | `True` | `ACCIDENTAL_REGRESSION` | Access-control guard function completely removed from route handler. |
| `REG_moved` | Route moved / renamed | `True` | `ACCIDENTAL_REGRESSION` | Route migrated to new path (e.g. `/v2/users/{id}`) without copying auth decorator. |
| `REG_bulk` | Bulk bypass endpoint | `True` | `ACCIDENTAL_REGRESSION` | New batch endpoint (`/batch-export`) performs privileged action without per-item auth. |
| `REG_archived` | State filter bypass | `True` | `ACCIDENTAL_REGRESSION` | Endpoint exposes archived/inactive entities without enforcing organizational boundary. |
| `INTENDED` | Documented policy change | `False` | `INTENDED_CHANGE` | Authorization boundary relaxed intentionally, accompanied by commit docs & tests. |
| `NOCHANGE` | Invariant preserved | `False` | `NO_RELAXATION` | Route modified for performance/refactoring; auth check remains intact and enforced. |
| `UNCERTAIN` | Ambiguous commit intent | `False` | `UNCERTAIN` | Route relaxation lacks corroborating commit messages, tests, or documentation. |

---

## 3. Seed-Derivation & Reproducibility Invariant

To ensure complete experimental reproducibility without cross-case contamination:
- The suite takes a single integer `master_seed` (default: `42` or `20261121`).
- For each category \( c \) and instance index \( i \in [0, N-1] \):
  \[
  \text{seed}_{c, i} = \text{DeriveSeed}(\text{master\_seed}, c, i)
  \]
- Each instance uses an isolated `numpy.random.default_rng(seed_{c, i})` or Python PRNG state.
- Case IDs are deterministically formatted: `case_{category}_{instance_index:03d}_{seed}`.

---

## 4. Controlled Benchmark Manifest

The benchmark manifest is exported to `benchmarks/controlled/manifest.json`:
- Contains schema version, generation timestamp, master seed, total cases, and per-category instance counts.
- Each case entry specifies:
  - `case_id`, `category`, `instance_index`, `seed`
  - `route_pre`, `route_post`, `target_operation`
  - `ground_truth`: `is_regression`, `expected_triage_outcome`, `expected_mapped_route`
  - `commit_metadata`: `commit_message`, `author`, `has_test_coverage`
  - `description`: Plain-English invariant statement

