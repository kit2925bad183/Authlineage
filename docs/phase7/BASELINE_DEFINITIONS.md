# Phase 7: Evaluation Methods & Baseline Definitions

## 1. Overview & Fair Comparison Principles

To evaluate the contributions of Semantic Route Equivalence (SRE) and Policy Evolution Triage fairly, AuthLineage implements **7 standardized evaluation methods** adhering to strict experimental isolation:
1. **Zero Ground-Truth Contamination**: No baseline or ablation method has access to the benchmark case's `ground_truth` dict. All decisions must be computed exclusively from application state, route manifests, request replays, or commit metadata.
2. **Uniform Probe Budgets**: Every method is monitored by a `ProbeCounter` with a hard maximum of 50 probes per case (`MAX_PROBE_BUDGET = 50`).
3. **Standardized Return Interface**: Every method returns a typed `MethodResult` containing `method_id`, `pred_regression`, `pred_triage`, `mapped_route`, `mapping_outcome`, `probe_count`, `runtime_ms`, and `details`.

---

## 2. Full System and Ablations

### 1. `authlineage_full` (AL-full)
- **Full AuthLineage Pipeline**:
  - Uses witness generation on the pre-release route.
  - Invokes Semantic Route Equivalence (SRE) across candidate post-release routes using multi-dimensional matching (path similarity, effect fingerprints, schema, and mutation checks).
  - Evaluates the effect oracle on the mapped route.
  - If relaxed, executes the deterministic Policy Evolution Triage decision tree with commit intent corroboration.
- **Expected Behavior**: High precision (avoids false alarms on `INTENDED`), high recall (captures `REG_moved` and `REG_bulk`).

### 2. `authlineage_no_sre` (AL-no-SRE) — Ablation
- Replaces Semantic Route Equivalence with strict identical-path replay.
- If a route was moved or renamed, it checks only the old path; if 404, it assumes no relaxation.
- **Expected Behavior**: High precision, but suffers dropped recall on `REG_moved`, `REG_bulk`, and versioned endpoints.

### 3. `authlineage_no_triage` (AL-no-triage) — Ablation
- Uses full SRE and effect oracle, but classifies any observed relaxation as a security regression without checking commit intent, tests, or documentation.
- **Expected Behavior**: High recall, but high False Positive Rate (FPR) on `INTENDED` changes (100% false alarms on intended updates).

---

## 4. Competitive Baselines

### 4. `poc_replay` (B1-PoC)
- Simulates standard security regression testing (e.g. CI curl / pytest exploit script).
- Replays the exact pre-release HTTP request strictly against the original URL path.
- Flags regression if HTTP status indicates success (200 OK).

### 5. `differential_replay_all_routes` (B2-diff)
- Brute-force replaying of the witness against every route in the post-release inventory.
- Flags regression if any route returns success.
- **Expected Behavior**: Catches moved routes, but triggers massive false positives whenever any unrelated open endpoint returns 200, and fails to differentiate intended changes.

### 6. `static_path_similarity` (B3-static)
- Uses syntactic string similarity (Levenshtein / token Jaccard) between route paths without executing application effects.
- Maps to the highest path-similarity match and checks response code.
- **Expected Behavior**: Fails when paths change substantially (e.g. `/users/1` -> `/batch-export`) or when path similarity is deceptive.

### 7. `effect_kind_only_mapping` (B5-effectkind)
- Matches routes based solely on coarse effect category (e.g. `MUTATION` vs `READ`) without deep schema, parameter, or invariant alignment.
- **Expected Behavior**: Prone to mapping to the wrong mutation endpoint when multiple state-modifying endpoints exist.

