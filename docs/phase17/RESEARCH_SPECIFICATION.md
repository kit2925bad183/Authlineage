# AUTHLINEAGE — RESEARCH SPECIFICATION FREEZE (v1.0.0-rc1)
## Formal Problem Formulation, Threat Model, Theoretical Guarantees & Evaluation Protocol

- **Document Version**: 1.0.0-rc1 (Frozen Specification)
- **Phase**: 17 — Independent Validation, Real-World Evaluation & Public Release
- **Status**: FROZEN & VERIFIED
- **Date**: 2026-11-26

---

### 1. Executive Summary & Research Identity

**AuthLineage** is a dynamic security testing and differential authorization regression localization framework for web applications across successive software releases. The central research challenge it solves is **detecting broken access control (BAC) regressions** introduced between Release $R_1$ and Release $R_2$ when routes undergo refactoring, renaming, path parameter alterations, or handler restructuring without generating debilitating false positives on intended policy changes.

---

### 2. Formal Problem Formulation

Let an application release $R \in \mathcal{R}$ be defined as a tuple:
$$R = \langle \mathcal{E}, \mathcal{P}, \mathcal{S}, \Omega \rangle$$
where:
- $\mathcal{E} = \{e_1, e_2, \dots, e_n\}$ is the finite set of executable HTTP endpoints (routes), where each endpoint $e = \langle m, u, \Phi \rangle$ consists of an HTTP method $m \in \{\text{GET}, \text{POST}, \text{PUT}, \text{DELETE}, \dots\}$, a parameterized URL template $u$, and parameter schema $\Phi$.
- $\mathcal{P} = \{p_{\text{anon}}, p_{\text{user}_A}, p_{\text{user}_B}, p_{\text{admin}}, \dots\}$ is the set of test principals with distinct privilege attributes, roles, and tenant domains.
- $\mathcal{S}$ is the underlying state space (database fixtures, tenant records, canary resources).
- $\Omega: \mathcal{E} \times \mathcal{P} \times \mathcal{S} \to \mathcal{O}$ is the dynamic execution effect oracle producing an observable outcome tuple:
  $$o = \langle c, \Delta s, \kappa, \tau \rangle$$
  comprising HTTP status code $c \in \mathbb{N}$, side-effect state delta $\Delta s$ (e.g., database mutation, row deletion, resource creation), canary leakage boolean $\kappa \in \{0, 1\}$, and response payload shape/telemetry $\tau$.

#### 2.1 The Cross-Release Authorization Regression Problem
Given two successive releases $R_1$ (baseline) and $R_2$ (candidate) under identical fixture state $\mathcal{S}_0$:
1. **Semantic Route Equivalence (SRE)**: Construct an injective alignment mapping:
   $$\mu: \mathcal{E}_1 \to \mathcal{E}_2 \cup \{\bot\}$$
   such that $\mu(e_1) = e_2$ iff $e_1$ and $e_2$ govern the same underlying conceptual resource and state capability despite syntactic URL mutations.
2. **Differential Replay & Effect Extraction**: For aligned route pair $(e_1, e_2)$ and principal $p \in \mathcal{P}$, observe differential execution:
   $$\Delta \Omega(p, e_1, e_2) = \Omega_2(e_2, p, \mathcal{S}_0) \ominus \Omega_1(e_1, p, \mathcal{S}_0)$$
3. **Policy Evolution Triage**: Classify the differential observation into one of four mutually exclusive, exhaustive verdicts:
   $$\mathcal{T}(\Delta \Omega) \in \{\text{ACCIDENTAL\_REGRESSION}, \text{INTENDED\_CHANGE}, \text{NO\_RELAXATION}, \text{UNCERTAIN}\}$$
4. **Evidence-Based Localization**: Produce a deterministic, verifiable audit trail $\mathcal{A}$ containing HTTP wire requests, response diffs, database mutation traces, and canary leakage tokens proving root cause without relying on non-deterministic external heuristics.

---

### 3. Core Research Questions (RQs)

- **RQ1 (Detection Accuracy & Completeness)**: Does AuthLineage achieve higher regression detection accuracy ($F_1$ score) compared to naive replay baselines, static path matching, and unstructured differential crawlers?
- **RQ2 (SRE Alignment Efficacy)**: To what extent does Semantic Route Equivalence resolve refactored, moved, and consolidated routes that cause 100% false negatives or misaligned comparisons in naive PoC replays?
- **RQ3 (Policy Evolution Triage Precision)**: Does the multi-stage policy evolution triage eliminate false alarms on intentional authorization tightening and restructuring while preserving zero false negatives on accidental privilege relaxations?
- **RQ4 (Statistical Defensibility)**: Are observed performance gains statistically significant under rigorous permutation tests, cluster sign-flip tests, and non-parametric bootstrap confidence intervals across diverse application clusters?
- **RQ5 (Real-World Feasibility)**: Can AuthLineage execute against authentic web frameworks (Flask, Django, MLflow, Wagtail) in realistic environments without modifying application source code?

---

### 4. Threat Model & Scope Boundaries

#### 4.1 In-Scope Threats
1. **Accidental Privilege Relaxation**: An endpoint accessible only to privileged role $p_{\text{admin}}$ in $R_1$ becomes accessible to low-privileged $p_{\text{user}_A}$ or unauthenticated $p_{\text{anon}}$ in $R_2$ due to decorator removal, middleware reordering, route refactoring, or flawed regex.
2. **Broken Object-Level Authorization (BOLA / IDOR)**: Tenant boundaries violated across releases where principal $p_{\text{user}_A}$ can mutate or view resources belonging to tenant $p_{\text{user}_B}$.
3. **Refactored Route Exposure**: Route `/api/v1/user/export` refactored to `/api/v2/bulk/export/users` with missing security controls.
4. **Privileged Side-Effect Mutation**: A route returning 403 Forbidden in HTTP status while silently executing database deletions or state modifications in $R_2$ (caught via $\Delta s$ state delta oracle).
5. **Canary Token Leakage**: Leakage of pre-seeded canary cryptographic tokens in response payloads across security boundaries.

#### 4.2 Out-of-Scope (Non-Goals)
1. **Zero-Day Cryptographic Breakage**: Breaking encryption algorithms or hash collisions.
2. **Memory Safety & Binary Exploits**: Memory corruption, buffer overflows, or kernel exploits.
3. **Distributed Denial of Service (DDoS)**: Volumetric network exhaustion.
4. **Social Engineering & Phishing**: Human credential theft.

---

### 5. Architectural Invariants & Guarantee Definitions

1. **State Isolation Invariant**: Every comparative probe probe-sequence must execute against a clean snapshot restore of fixture database state $\mathcal{S}_0$. No state pollution across principals or releases.
2. **Deterministic PRNG Invariant**: All test case randomization, parameter fuzzing, and canary token generation derive from an isolated cryptographic master seed (`seed = 20261121`).
3. **Evidence Non-Repudiation Invariant**: Every security finding must cite at least one content-addressed SHA-256 JSON artifact stored in `evidence_store/` containing raw wire headers, status codes, and database state hashes.
4. **Conservative Abstention Invariant**: When state observation is ambiguous or nondeterministic, triage MUST emit `UNCERTAIN` rather than guessing or fabricating an `ACCIDENTAL_REGRESSION`.

---

### 6. Benchmark Protocol & Evaluation Standards

- **Benchmark Size**: 30 independent synthetic application clusters, totaling 210 controlled comparative test cases (7 cases per instance: 4 regressions [`REG_archived`, `REG_bulk`, `REG_direct`, `REG_moved`], 1 `INTENDED`, 1 `NOCHANGE`, 1 `UNCERTAIN`).
- **Probe Budget Constraint**: Fixed maximum budget of $K = 50$ dynamic HTTP requests per endpoint pair.
- **Statistical Significance Threshold**: $\alpha = 0.05$, two-sided and one-sided sign-flip permutation tests ($B = 100,000$ flips), non-parametric bootstrap iterations ($B = 10,000$).
- **Reproducibility Manifest**: Complete case generation script `scripts/reproduce_all.py` producing bit-for-bit identical `summary.json` and `statistical_tests.json`.
