# Policy Evolution Triage (PET) — Test Verification Report

## 1. Executive Summary

- **Total Test Cases Executed**: 290
- **Total Test Cases Passed**: 290
- **Failed**: 0
- **Errors**: 0
- **Duration**: 35.99 seconds
- **Platform**: Python 3.14.6, Windows (win32), pytest 8.3.4
- **Date**: November 22, 2026

---

## 2. Test Suite Breakdown

### 2.1 Triage Core Test Suites (47 Tests)
- `tests/unit/triage/test_triage_rules.py` (15 tests): Verified ordered rule evaluation precedence, determinism, and evidence updates.
- `tests/unit/triage/test_triage_modes.py` (7 tests): Verified mode policies (`default`, `strict`, `lenient`) and mode-specific safety invariants.
- `tests/unit/triage/test_triage_evidence.py` (7 tests): Verified deduplication, single-source collation (release notes + changelogs), and deterministic hashing.
- `tests/acceptance/triage/test_triage_api_and_db.py` (6 tests): Verified REST endpoints, SQLite persistence, history preservation during re-evaluation, and migration rollback/reapply.
- `tests/unit/test_triage.py` (12 tests): Verified backwards compatibility with legacy benchmark harness callers.

### 2.2 Complete Platform Regression Suites (243 Tests)
- Core Domain Models & Provenance (`tests/unit/core/`): 22 passed.
- Framework Adapters (`tests/unit/adapters/`, `tests/integration/`): 43 passed.
- Execution Targets & Safety Guardrails (`tests/unit/execution/`): 38 passed.
- Effect Oracle & SQL Check (`tests/unit/oracle/`, `tests/integration/oracle/`): 44 passed.
- Semantic Route Equivalence (`tests/unit/sre/`, `tests/integration/sre/`): 54 passed.
- Controlled Benchmarks & Reporting (`tests/unit/benchmark/`): 42 passed.

---

## 3. Detailed Matrix: 20 Core Research Acceptance Cases

| Case | Test Description | Input / Evidence Conditions | Expected Verdict | Actual Verdict | Status |
| :---: | :--- | :--- | :---: | :---: | :---: |
| 1 | SRE Abstention | `mapping_outcome = "ABSTAIN"` | `INSUFFICIENT` (`R1_sre_abstain`) | `INSUFFICIENT` | **PASS** |
| 2 | Unstable Mapping | `observation_stable = False` | `INSUFFICIENT` (`R1_unstable_observation`) | `INSUFFICIENT` | **PASS** |
| 3 | Failed Legitimate Control | `legit_control_ok = False` | `INSUFFICIENT` (`R1_control_failed`) | `INSUFFICIENT` | **PASS** |
| 4 | No Authorization Relaxation | `relaxed = False` | `NO_RELAXATION` (`R2_no_relaxation`) | `NO_RELAXATION` | **PASS** |
| 5 | Reverted Security Fix Hunk | `fix_hunk_removed = True` | `REGRESSION` (`R3_anti_intent`) | `REGRESSION` | **PASS** |
| 6 | Localized Route Relaxation | `relaxation_localized = True` | `REGRESSION` (`R3_anti_intent`) | `REGRESSION` | **PASS** |
| 7 | Later Release Restored Fix | `later_fix_restored = True` | `REGRESSION` (`R3_anti_intent`) | `REGRESSION` | **PASS** |
| 8 | Corroborated Policy Evolution | `test_asserts_new_access` + `release_note` | `INTENDED` (`R4_corroborated_intent`) | `INTENDED` | **PASS** |
| 8b| Corroborated with Changelog | `test_asserts_new_access` + `changelog` | `INTENDED` (`R4_corroborated_intent`) | `INTENDED` | **PASS** |
| 9 | Commit Message Alone | `commit_msg` alone | `UNCERTAIN` (`R5_commit_only`) | `UNCERTAIN` | **PASS** |
| 10 | Documentation Alone | `release_note` alone | `UNCERTAIN` (`R5_doc_only`) | `UNCERTAIN` | **PASS** |
| 11 | Executable Test Alone | `test_asserts_new_access` alone | `UNCERTAIN` (`R5_test_only`) | `UNCERTAIN` | **PASS** |
| 12 | Contradictory Evidence | Anti-intent + Test + Release Note | `UNCERTAIN` (`R5_contradiction`) | `UNCERTAIN` | **PASS** |
| 13 | Single-Source Collation A | Release Note + Changelog (same change) | Count = 1 Doc Source | Count = 1 Doc Source | **PASS** |
| 14 | Single-Source Collation B | Test + Release Note + Changelog | `INTENDED` (Count = 1) | `INTENDED` | **PASS** |
| 15 | Strict Independent Docs | Strict mode requires 2 docs; single yields | `UNCERTAIN` (`R5_strict_doc_only`) | `UNCERTAIN` | **PASS** |
| 16 | Deduplication Integrity | Duplicate evidence hashes | Filtered to 1 instance | Filtered to 1 instance | **PASS** |
| 17 | Deterministic Hashing | 10 repeated evaluations with identical inputs | Identical SHA-256 result fingerprint | Byte-identical | **PASS** |
| 18 | Updated Evidence Hash | Changing description or evidence item | Divergent SHA-256 fingerprint | Divergent | **PASS** |
| 19 | History-Preserving Re-eval | Re-evaluating run under strict mode | New run ID created, old run untouched | Old untouched | **PASS** |
| 20 | API Invalid Input Handling | Missing mandatory fields | HTTP 400 with explanation | HTTP 400 | **PASS** |

---

## 4. Frontend Verification

- **Command**: `npm run build --prefix frontend`
- **TypeScript Checking**: `tsc` passed with 0 errors.
- **Vite Bundler**: Built production bundle in 6.79s (`dist/index.html`, `dist/assets/index-hZy1dCDl.css`, `dist/assets/index-OijwWLOD.js`).
- **Pages Verified**:
  - `TriageInspectorPage.tsx`: Live mode switching, target context, rule-trace breakdown, and re-evaluation.
  - `EvidenceExplorerPage.tsx`: Structural grouping into Anti-Intent, Executable Test, Documentation, and Commit categories.
