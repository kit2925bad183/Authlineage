# Phase 8: Experiment Design & Evaluation Framework

## 1. Research Question & Problem Formulation

In modern web development, authorization regressions frequently occur across releases when route handlers are refactored, moved, versioned, or bundled into batch operations without preserving required access-control guards.

AuthLineage poses the following central research question:
> **Can combining Semantic Route Equivalence (SRE), policy-evolution triage, and controlled effect-based verification improve the detection of authorization regressions while eliminating false alarms on intended policy changes?**

To empirically evaluate this question, Phase 8 establishes a rigorous, controlled experiment comparing the full AuthLineage system against its ablations and representative baseline detection paradigms.

---

## 2. The 7 Evaluated Methods

All methods operate under strictly fair and identical evaluation constraints:
- Evaluated on the same 210 benchmark cases across 30 independent application instances (seeds).
- No method receives ground-truth labels.
- All methods are subject to a uniform probe budget ceiling of 50 requests per case (`MAX_PROBE_BUDGET = 50`).

### 1. `authlineage_full` (AL-full: Proposed Full Pipeline)
- **Components**: Witness generation + Multi-attribute Semantic Route Equivalence (SRE) + Effect Oracle + Deterministic Policy Evolution Triage (R1–R5) + Bisection Localization.
- **Workflow**: Generates an authorized witness on the pre-release target. Matches candidate post-release routes using SRE ($e_1$ HTTP method, $e_2$ resource identity binding, $e_5$ effect kind, $e_6$ state transition, and $e_4$ schema similarity). Evaluates the effect oracle on the mapped candidate. If a relaxation is observed, executes the deterministic triage decision tree to verify commit intent, test coverage, and documentation.

### 2. `authlineage_no_sre` (AL-no-SRE: Ablation without SRE)
- **Ablation Goal**: Measure the specific recall contribution of Semantic Route Equivalence.
- **Mechanism**: Replaces SRE matching with naive original-route replay. If a route was moved, renamed, or converted into a bulk endpoint, it checks only the old path (which typically returns 404 Not Found), concluding that no relaxation occurred.

### 3. `authlineage_no_triage` (AL-no-triage: Ablation without Policy Triage)
- **Ablation Goal**: Measure the false-positive reduction contributed by Policy Evolution Triage.
- **Mechanism**: Retains SRE and the effect oracle, but classifies every observed authorization relaxation as an accidental security regression without inspecting commit intent, developer documentation, or test suite changes.

### 4. `poc_replay` (B1-PoC: Naive Replay Baseline)
- **Baseline Paradigm**: Standard security regression testing (e.g. CI curl / pytest exploit script).
- **Mechanism**: Replays the exact pre-release HTTP request strictly against the original URL path. Flags a regression if HTTP status indicates success (200 OK).

### 5. `differential_replay_all_routes` (B2-diff: Brute-Force Route Replay)
- **Baseline Paradigm**: Brute-force differential testing.
- **Mechanism**: Replays the witness request against every route in the post-release application inventory without semantic alignment. Flags a regression if any route returns success.

### 6. `static_path_similarity` (B3-static: Syntactic String Similarity)
- **Baseline Paradigm**: Static syntactic route mapping.
- **Mechanism**: Computes token/Levenshtein similarity between route paths. Replays the witness against the highest string-similarity match and checks response status.

### 7. `effect_kind_only_mapping` (B5-effectkind: Coarse Effect Mapping)
- **Baseline Paradigm**: Coarse effect-based matching without relational constraints.
- **Mechanism**: Matches routes solely by general mutation vs. read effect category without enforcing parameter role alignment, schema compatibility, or state transitions.

---

## 3. The 7 Controlled Benchmark Categories

| Category | Description | Ground Truth Regression | Expected Triage Label |
| :--- | :--- | :---: | :--- |
| `REG_direct` | Access control guard function deleted directly from handler | `True` | `ACCIDENTAL_REGRESSION` |
| `REG_moved` | Route moved/renamed (e.g. `/v2/users/{id}`) without guard | `True` | `ACCIDENTAL_REGRESSION` |
| `REG_bulk` | Batch endpoint (`/batch-export`) bypasses per-item check | `True` | `ACCIDENTAL_REGRESSION` |
| `REG_archived` | Filter bypass exposing archived/inactive entities | `True` | `ACCIDENTAL_REGRESSION` |
| `INTENDED` | Legitimate policy expansion documented with tests | `False` | `INTENDED_CHANGE` |
| `NOCHANGE` | Invariant preserved during performance refactor | `False` | `NO_RELAXATION` |
| `UNCERTAIN` | Uncorroborated commit message intent without tests | `False` | `UNCERTAIN` |

---

## 4. Experimental Isolation & Anti-Contamination

1. **Information Horizon**: Methods receive only `(target, witness, candidate_routes, commit_info)`. The case object's `ground_truth` and `is_regression` fields are completely inaccessible to method code.
2. **Deterministic Seed Derivation**: Master seed `20261121` derives isolated PRNG states per category instance:
   \[
   \text{seed}_{c, i} = \text{DeriveSeed}(\text{master\_seed}, c, i)
   \]
3. **Execution Safety**: Execution occurs strictly in-process using Werkzeug test targets with loopback host verification. Zero egress to external networks is permitted.

