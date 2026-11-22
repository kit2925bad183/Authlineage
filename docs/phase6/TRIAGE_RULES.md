# Policy Evolution Triage (PET) — Ordered Decision Rules Specification

## 1. Overview and Core Philosophy

In long-lived software systems, authorization policy changes between releases fall into two fundamentally distinct categories:
1. **Accidental Authorization Regressions**: A security restriction was unintentionally removed, bypassed, or weakened during refactoring, route restructuring, or feature additions.
2. **Intentional Policy Evolutions**: The authorization relaxation was planned and intended by the developers (e.g., exposing public telemetry endpoints, making documentation readable by all users, or refactoring permission tiers).

AuthLineage's Policy Evolution Triage (PET) engine is a 100% deterministic, rule-based expert system that evaluates observed authorization relaxations across software releases.

> [!IMPORTANT]
> **Deterministic & Explainable**: The triage engine uses strictly typed evidence and ordered decision rules. It does **NOT** use machine learning, large language models (LLMs), or probabilistic heuristics. Every triage outcome is reproducible byte-for-byte and accompanied by a structured explanation.

---

## 2. The Five Triage Outcomes

Every evaluated change produces exactly one of five distinct categorical outcomes:

| Outcome | Definition | Security Meaning |
| :--- | :--- | :--- |
| `INSUFFICIENT` | Route mapping abstained, probe observations were unstable, or legitimate control probe failed. | Analysis cannot proceed with scientific certainty. Prevents false positive alarms when endpoints are broken or ambiguous. |
| `NO_RELAXATION` | Probe confirmed that no flip-set permission class was newly permitted on the target route. | Normal behavior; existing authorization controls remain enforced. |
| `REGRESSION` | An observed relaxation is accompanied by strong anti-intent evidence without credible contradictory intent. | High-priority security vulnerability: an authorization check was accidentally dropped or bypassed. |
| `INTENDED` | An observed relaxation is corroborated by both an automated test asserting new access AND official documentation. | Intentional feature change: developers consciously designed the endpoint to be accessible. |
| `UNCERTAIN` | An observed relaxation has ambiguous, contradictory, or single-source weak evidence. | Requires human security review before classification. |

---

## 3. Ordered Decision Rules Hierarchy

Rules are evaluated in strict priority order. The first rule whose precondition is met terminates evaluation:

```mermaid
flowchart TD
    Start["Observation & SRE Input"] --> R1{"Rule 1: Sufficiency Check<br/>(SRE abstain? Control failed? Unstable?)"}
    R1 -- Yes --> Insufficient["INSUFFICIENT"]
    R1 -- No --> R2{"Rule 2: Relaxation Check<br/>(Was access actually relaxed?)"}
    R2 -- No --> NoRelaxation["NO_RELAXATION"]
    R2 -- Yes --> Contra{"Contradiction Check<br/>(Strong Anti-Intent + Intent?)"}
    Contra -- Yes --> UncertainContra["UNCERTAIN (R5_contradiction)"]
    Contra -- No --> R3{"Rule 3: Anti-Intent Check<br/>(Fix hunk removed? Localized relaxation?)"}
    R3 -- Yes --> Regression["REGRESSION (R3_anti_intent)"]
    R3 -- No --> R4{"Rule 4: Corroborated Intent<br/>(Executable Test AND Documentation?)"}
    R4 -- Yes --> Intended["INTENDED (R4_corroborated_intent)"]
    R4 -- No --> R5{"Rule 5: Fallback & Modes<br/>(Lenient bare relaxation vs Default/Strict?)"}
    R5 -- "Lenient (Bare)" --> RegPresume["REGRESSION (R5_lenient_presumption)"]
    R5 -- "Default / Strict" --> UncertainFallback["UNCERTAIN"]
```

### Rule 1: Data Sufficiency Verification (`INSUFFICIENT`)
Before evaluating policy intent, the underlying empirical observations must be sound:
- `mapping_outcome == "ABSTAIN"` $\rightarrow$ `R1_sre_abstain`
- `mapping_outcome == "NOT_FOUND_VERIFIED"` $\rightarrow$ `R1_not_found`
- `legit_control_ok == False` $\rightarrow$ `R1_control_failed` (operation broken or inaccessible to legitimate owner)
- `observation_stable == False` $\rightarrow$ `R1_unstable_observation` (non-deterministic probe results)

### Rule 2: No Authorization Relaxation (`NO_RELAXATION`)
- `relaxed == False` $\rightarrow$ `R2_no_relaxation`. If the flip-set test showed that the unauthorized role was still denied, no regression occurred.

### Contradiction Check (`UNCERTAIN`)
- If strong anti-intent evidence (e.g., deleted security check) coexists with intent evidence (e.g., release note), the situation is ambiguous and cannot be automatically confirmed as intentional $\rightarrow$ `R5_contradiction`.

### Rule 3: Accidental Authorization Regression (`REGRESSION`)
- Preconditions: Relaxation is verified, strong anti-intent evidence exists, and no contradictory intent evidence exists $\rightarrow$ `R3_anti_intent`.
- Anti-Intent Evidence Types:
  - `fix_hunk_removed`: A git diff indicates that a prior security fix commit was reverted or removed during refactoring.
  - `relaxation_localized`: Only one of several semantically equivalent routes had its authorization check dropped.
  - `later_fix_restored`: A subsequent release or hotfix restored the authorization denial.

### Rule 4: Corroborated Intentional Evolution (`INTENDED`)
- Preconditions: Relaxation is verified, NO anti-intent evidence exists, and **BOTH** of the following criteria are satisfied:
  1. An executable test (`test_asserts_new_access`) asserting that the unauthorized role now receives 200 OK.
  2. At least one independent corroborating documentation source (`release_note` or `changelog`).
- Rule ID: `R4_corroborated_intent`.

### Rule 5: Uncertain Ambiguous Evolution (`UNCERTAIN`)
If none of the higher-precedence rules match, Rule 5 classifies the relaxation based on the active triage mode:
- **Commit Message Alone**: `R5_commit_only` $\rightarrow$ `UNCERTAIN`. Developer commit text is informal and never suffices for `INTENDED`.
- **Executable Test Alone**: `R5_test_only` $\rightarrow$ `UNCERTAIN`. Test might be accidental or poorly scoped.
- **Documentation Alone**: `R5_doc_only` / `R5_strict_doc_only` $\rightarrow$ `UNCERTAIN`. Documentation might be aspirational or inaccurate without code verification.
- **Unexplained Relaxation**:
  - In `default` mode: `R5_no_evidence` $\rightarrow$ `UNCERTAIN`.
  - In `strict` mode: `R5_no_evidence` $\rightarrow$ `UNCERTAIN`.
  - In `lenient` mode: `R5_lenient_presumption` $\rightarrow$ `REGRESSION` (assumes developer silence indicates an accidental regression).

---

## 4. Invariant Rules & Evidence Accounting

### 4.1 Single-Source Collation Rule
Changelogs are frequently generated directly from release notes or vice versa. Therefore:
$$\text{count}(\text{release\_note} \cup \text{changelog}) \equiv 1 \text{ documentation source}$$
Supplying both a release note and a changelog for the same release provides exactly 1 documentation source towards Rule 4.

### 4.2 Content Hashing & Deduplication
Every evidence item is content-addressed via `sha256_json` over its canonical attributes:
$$\text{content\_hash} = \text{SHA-256}(\text{evidence\_type} \parallel \text{source\_file} \parallel \text{source\_commit} \parallel \text{description} \parallel \text{verified})$$
Duplicate evidence submissions with identical content hashes are deduplicated prior to evaluation and cannot artificially inflate evidence counts.
