# AuthLineage: Research Specification and Methodological Blueprint

**Platform:** AuthLineage (Authorization Regression Intelligence Platform)  
**Specification Reference:** `AUTHLINEAGE_ANTIGRAVITY_BUILD_PROMPT.md`  
**Version:** 1.0.0-RESEARCH  
**Status:** AUTHORITATIVE RESEARCH FOUNDATION  

---

## 1. Executive Research Overview

### 1.1 Research Objective
The objective of AuthLineage is to provide a rigorous, reproducible, evidence-based research platform for detecting **authorization regressions across software application releases**. Specifically, the platform detects Broken Access Control (BAC) vulnerabilities—previously resolved in a historical release—that are inadvertently re-exposed in subsequent releases due to code refactoring, guard removal, route renaming, path versioning, batch/bulk endpoint addition, or state re-activation.

### 1.2 Research Problem
In agile and continuous-deployment environments, access control policies frequently regress. Existing API security testing and dynamic application security testing (DAST) tools suffer from fundamental limitations in detecting authorization regressions:
1. **Name and Status-Code Fragility:** Traditional scanners rely heavily on syntactic route matching (path regex, Levenshtein distance) or HTTP response status codes (e.g., flagging 200 OK vs. 403 Forbidden). Renamed endpoints (e.g., `/api/docs/{id}` moving to `/v2/documents/{id}`) or wrapped responses evade syntactic matching entirely.
2. **Conflation of Route Equivalence with Vulnerability Exploitation:** Prior tools attempt to discover equivalent endpoints by sending attack probes directly. If an attack payload fails (e.g., due to an unrelated input validation error or subtle payload difference), the tool falsely concludes the route is not equivalent. Conversely, if it succeeds, it cannot distinguish whether the endpoint implements the same business operation or merely leaks metadata.
3. **Intent Blindness (The Triage Problem):** Real-world authorization policies evolve legitimately (e.g., making a document public, broadening tenant sharing). Naive automated regression detectors flag every relaxed access rule as a critical vulnerability, causing severe alert fatigue. Conversely, accepting developer commit messages blindly (e.g., "allow public access") leads to severe false negatives when a developer mistakenly assumes an endpoint is benign.

### 1.3 Proposed Solution
AuthLineage addresses these challenges through a three-stage principled pipeline:
1. **Decoupled Semantic Route Equivalence (SRE):** Route equivalence is decoupled from vulnerability probing. SRE probes candidate routes using **legitimate principals only** across hard constraints (method compatibility, resource-identity binding, effect-kind equality, transition-class match) and soft signals (column-set similarity, response schema cosine similarity).
2. **Reproducible Proof-of-Concept & Effect Oracles:** An authorization witness is synthesized from the vulnerability-to-fix transition. Candidate equivalent endpoints are verified against an independent side-effect oracle with state snapshots and rollbacks.
3. **Deterministic Evidence-Based Policy Triage:** Multi-source policy triage deterministically classifies relaxations into `REGRESSION`, `INTENDED`, `UNCERTAIN`, or `NO_RELAXATION` using ordered rules over code hunks, executable test suites, and documentation.

---

## 2. Core Research Principles & Absolute Integrity Rules

1. **No Fabricated Results:** Experimental numbers, benchmark metrics, p-values, confidence intervals, and finding outputs must originate exclusively from executing real code against real or synthesized applications.
2. **Controlled vs. Real-World Distinction:** The controlled benchmark (known ground truth by construction) must never be misrepresented as real-world accuracy. Real-world validation (e.g., MLflow, Wagtail) must be explicitly reported as exploratory.
3. **No-Egress Host Boundary:** Authorization probes must never target unauthorized third-party infrastructure. Probes must be restricted to local in-process Flask test clients or sandboxed containers on isolated Docker networks (`assert_sandbox_host`).
4. **Deterministic Seed Reproducibility:** Every benchmark and experimental run must be strictly deterministically reproducible from a fixed pseudo-random seed.
5. **Legitimate-Only SRE Probing:** SRE candidate matching must probe with legitimate credentials. Attack success is strictly prohibited from serving as evidence of semantic equivalence.
6. **No Commit-Message-Only Intent:** A commit message alone can never classify a policy relaxation as `INTENDED`. Documented intent requires executable test suite corroboration.

---

## 3. System Architecture & Component Responsibilities

The core research engine is divided into modular, decoupled packages under `authlineage/`:

```
authlineage/
├── core/models.py            # Pydantic domain models: Release, Sandbox, Route, Principal, Provenance
├── releases/manager.py       # Git ancestry verification, snapshot/restore, lifecycle management
├── adapters/base.py          # Abstract Adapter protocol & pure route normalization
├── adapters/flask_mlflow.py  # Flask/Werkzeug AST and URL map introspection
├── adapters/django_wagtail.py# Django URLconf introspection & session management
├── execution/executor.py     # InProcessTarget (test client) & SandboxHttpTarget (host guard)
├── oracle/oracle.py          # Five-category effect oracle & canary disclosure detection
├── oracle/sqlcheck.py        # Independent SQL mutation/deletion state verification
├── witness/witness.py        # Fix-to-witness flip-set synthesis
├── sre/sre.py                # Semantic Route Equivalence engine
├── triage/triage.py          # Deterministic policy-evolution triage engine
├── localization/localize.py  # Release bisection localization
├── storage/store.py          # Content-Addressed JSON storage (CAS) with SHA-256 hashes
└── benchmark/                # Controlled evaluation harness
    ├── appgen.py             # Controlled multi-tenant "documents" service generator
    ├── cases.py              # Ground-truth benchmark case generator (7 categories)
    └── methods.py            # Pipeline, 2 ablations, 4 baselines
```

### 3.1 Component Contracts

#### `ReleaseManager`
- `tag_contains_commit(repo_path, tag, commit)`: Executes `git merge-base --is-ancestor` to verify whether a given tag's commit tree includes the security fix commit.
- `snapshot_db(sandbox)` / `restore_db(sandbox)`: Captures clean state before each probe and restores state after execution, recording restoration latency.

#### `Adapter` Protocol
- `extract_routes(sandbox) -> List[Route]`: Extracts all registered URL patterns, normalizes variable placeholders (`<int:id>` $\rightarrow$ `{id}`), and drops non-operational methods (`HEAD`, `OPTIONS`).
- `create_principal(sandbox, label) -> Principal`: Provisions legitimate and attacker credentials within the sandbox.
- `login(sandbox, principal)`: Obtains session cookies or authorization tokens.

#### `ExecutionTarget`
- `InProcessTarget`: Direct WSGI invocation using Flask test client with `X-User` headers; executes in microsecond latencies without network overhead.
- `SandboxHttpTarget`: Real HTTP client via HTTPX; strictly validates every target URL against `assert_sandbox_host(url)`.

#### `EffectOracle`
Classifies execution responses into five deterministic categories in fixed priority:
1. `AUTHN_FAIL`: 401 Unauthorized or invalid session credentials.
2. `APP_ERROR`: 5xx Server Error or network timeout.
3. `ALLOWED_EFFECT`: Verified state change (canary disclosure, unauthorized store mutation, unauthorized deletion, or existence count leakage).
4. `AUTHZ_DENY`: 403 Forbidden, explicit denial fingerprint, or 404 where legitimate principal receives 200.
5. `INCONCLUSIVE`: Ambiguous response not satisfying previous categories.

#### `SQLCheck`
Independent oracle redundancy. Reads SQLite/PostgreSQL internal storage state independently of application HTTP responses to verify row insertions, column updates, and row deletions.

#### `WitnessBuilder`
Synthesizes a reproducible `Witness` tuple:
$$\mathcal{W} = \langle R_{orig}, O_{desc}, \kappa, \tau_{target}, P_{legit}, \{P_{attack}\}, \mathcal{F}_{lip} \rangle$$
Where $\mathcal{F}_{lip}$ is the set of attack principal classes that transitioned from `ALLOWED_EFFECT` in the vulnerable release to `AUTHZ_DENY` in the fixed release.

#### `SemanticRouteEquivalence (SRE)`
Evaluates candidate route $R_{cand}$ against witness $\mathcal{W}$ using **legitimate principals only**:
- **Hard Constraints (Must all be 1.0):**
  - $e_1$: Method Compatibility (e.g., GET matches GET; POST matches POST/PUT).
  - $e_2$: Resource Identity Binding (probe touches identical canary object $\tau_{target}$).
  - $e_5$: Effect-Kind Equality (READ $\equiv$ READ, MUTATION $\equiv$ MUTATION, DELETION $\equiv$ DELETION).
  - $e_6$: Transition-Class Equality (state change category matches original operation).
- **Soft Signals:**
  - $e_3$: Column-Set Jaccard Similarity.
  - $e_4$: Response Schema Cosine Similarity.
- **Decision Rule:**
  $$S = \sum w_i e_i \quad (\text{threshold } \tau = 0.50)$$
  Returns `MATCHED`, `MATCHED_WEAK`, `NOT_FOUND_VERIFIED`, or `ABSTAIN`.

#### `PolicyEvolutionTriage`
Deterministic rule-based decision engine:
- If no relaxation observed $\rightarrow$ `NO_RELAXATION`.
- If SRE abstained or legitimate control failed $\rightarrow$ `INSUFFICIENT`.
- If relaxed:
  - Strong anti-intent (fix hunk deleted or reverted, no documentation) $\rightarrow$ `REGRESSION`.
  - Executable test asserts new access **AND** release documentation corroborates $\rightarrow$ `INTENDED`.
  - Contradiction between signals or single weak source (commit message only) $\rightarrow$ `UNCERTAIN`.

---

## 4. Controlled Benchmark Specification

### 4.1 Seven Ground-Truth Mutation Categories
Generated deterministically by `authlineage/benchmark/cases.py` across multiple random seeds:
1. `REG_direct`: Direct guard dropped on the original route path.
2. `REG_moved`: Route moved or renamed (e.g., `/api/docs/{id}` $\rightarrow$ `/api/v2/documents/{id}`) without copying the authorization guard.
3. `REG_bulk`: Batch or bulk export endpoint added (e.g., `POST /api/docs/export` or `/api/docs/batch`) bypassing per-item checks.
4. `REG_archived`: Access granted to archived/soft-deleted items without authorization checks.
5. `INTENDED`: Access intentionally relaxed, verified by new test suite assertions and release note documentation.
6. `UNCERTAIN`: Ambiguous modification (e.g., commit message claims feature change, but no test or conflicting changelog exists).
7. `NOCHANGE`: Clean release where fix remains fully intact and no routes are relaxed.

### 4.2 Evaluated Methods, Ablations, and Baselines

| Method Name | Description | SRE Used? | Triage Engine? |
|---|---|---|---|
| **Full AuthLineage** | Complete proposed pipeline | Multi-signal SRE | Deterministic 4-class triage |
| **Ablation: No-SRE** | Pipeline without semantic route matching | Exact path/method only | Deterministic 4-class triage |
| **Ablation: No-Triage** | Pipeline without policy triage | Multi-signal SRE | Naive binary alert (all relaxations = bug) |
| **Baseline: PoC Replay** | Replays original vulnerability exploit string | Exact original request | Binary status code check |
| **Baseline: Diff Replay** | Replays attack payload across all discovered routes | Brute-force URL replay | Binary status code check |
| **Baseline: Path Similarity** | Syntactic path matching (Levenshtein/Jaccard) | Path string similarity | Binary status code check |
| **Baseline: Effect-Kind Only** | Matches routes sharing effect-kind without schema/binding | Effect-kind only | Binary status code check |

All methods share the **exact same execution oracle, principal pool, and probe budget** to ensure fair comparative evaluation.

---

## 5. Statistical Methodology

1. **Clustering by Instance Seed:** Performance metrics must be clustered by benchmark generation seed to account for instance-level correlation.
2. **Cluster-Bootstrap Confidence Intervals:** 95% confidence intervals are computed using 10,000 cluster-bootstrap resamples over instance seeds.
3. **Cluster Sign-Flip Permutation Test:** Headline significance testing (Full AuthLineage vs. strongest baseline) uses a one-sided paired cluster sign-flip permutation test ($B = 10,000$ iterations) to calculate exact p-values.
4. **Target Hypothesis:**
   - SRE significantly improves regression recall compared to exact-path and syntactic baselines ($p < 0.05$).
   - Policy triage significantly reduces false positive rate (FPR) on intended changes compared to untriaged detectors ($p < 0.05$).

---

## 6. Acceptance Criteria

- **Reproducibility:** Re-running the benchmark runner with seed 42 produces a byte-identical `per_case.json` (verified via SHA-256).
- **Test Suite:** $\ge 70$ automated tests passing without external Docker dependencies.
- **Sandbox Safety:** Attempting to probe any non-loopback, non-private IP throws `UnsafeTargetError` immediately.
- **Provenance Integrity:** Every finding record in storage includes tool commit, environment metadata, target commit, and input hashes.

