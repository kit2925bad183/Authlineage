# Policy Evolution Triage (PET) — Triage Modes Specification

## 1. Research Motivation

In empirical research on authorization regressions, different environments impose different risk tolerances:
- **Default Production Mode (`default`)**: Balanced sensitivity and precision. Minimizes developer alert fatigue while ensuring accidental regressions are flagged and intentional relaxations are recognized when properly corroborated.
- **Strict Compliance Mode (`strict`)**: Zero-trust stance. Used in regulated industries (healthcare, banking, defense) where any ambiguity in authorization policy evolution must be audited by human security personnel.
- **Lenient Security-First Mode (`lenient`)**: Aggressive detection stance. Assumes that any authorization relaxation lacking affirmative proof of developer intent is a potential regression.

---

## 2. Mode Policy Configuration Matrix

The triage engine parameterizes mode behaviors via the strongly-typed `ModePolicy` structure:

| Policy Attribute | `default` | `strict` | `lenient` |
| :--- | :---: | :---: | :---: |
| `min_doc_sources` | 1 | 2 | 1 |
| `require_executable_tests` | `True` | `True` | `True` |
| `strict_document_scrutiny` | `False` | `True` | `False` |
| `presume_regression_on_unexplained_relaxation` | `False` | `False` | `True` |
| **Commit Message Alone Verdict** | `UNCERTAIN` | `UNCERTAIN` | `UNCERTAIN` |
| **Uncorroborated Test Alone Verdict** | `UNCERTAIN` | `UNCERTAIN` | `UNCERTAIN` |
| **Uncorroborated Doc Alone Verdict** | `UNCERTAIN` | `UNCERTAIN` | `UNCERTAIN` |
| **Unexplained Relaxation Verdict (Zero Evidence)** | `UNCERTAIN` | `UNCERTAIN` | `REGRESSION` |

---

## 3. Detailed Mode Behaviors

### 3.1 `default` Mode (Balanced Precision)
- **Philosophy**: Standard software engineering practice.
- **Classification of Unexplained Changes**: If an authorization relaxation occurs without anti-intent evidence and without intent evidence, it is classified as `UNCERTAIN`. This routes the finding to security reviewers without prematurely asserting a CVE or declaring false alarms.
- **Corroborated Intent**: Requires 1 executable test asserting access AND 1 documentation source (release note or changelog).

### 3.2 `strict` Mode (Zero-Trust Auditing)
- **Philosophy**: Complete documentary and test verification.
- **Classification of Documentation**: Scrutinizes single documentation sources heavily (`R5_strict_doc_only`). Even if a release note exists, it is strictly classified as `UNCERTAIN` unless accompanied by comprehensive verification.
- **Corroborated Intent**: Requires at least 2 independent documentation sources in addition to automated test suite confirmation.

### 3.3 `lenient` Mode (Defensive Bias)
- **Philosophy**: Maximum sensitivity to potential security vulnerabilities.
- **Classification of Unexplained Changes**: Adopts the presumption that an unexplained authorization relaxation is an accidental regression (`R5_lenient_presumption` $\rightarrow$ `REGRESSION`).
- **Safety Boundary**: Despite the lenient posture, safety invariants are strictly upheld. Even in lenient mode:
  - Commit message text alone **NEVER** yields `INTENDED`.
  - Failed controls or SRE abstentions **NEVER** yield `REGRESSION` (Rule 1 takes precedence).

---

## 4. Invariant Safety Floor

Across all three modes, four universal security invariants are maintained:

```mermaid
graph LR
    Inv1["Invariant 1<br/>Commit Alone != INTENDED"] --- AllModes["All Modes<br/>(default, strict, lenient)"]
    Inv2["Invariant 2<br/>Failed Control != REGRESSION"] --- AllModes
    Inv3["Invariant 3<br/>SRE Abstain != REGRESSION"] --- AllModes
    Inv4["Invariant 4<br/>Test + Doc Required for INTENDED"] --- AllModes
```

1. **Commit Invariant**: Commit messages alone are unverified developer prose; they can never authorize or validate an intentional policy relaxation.
2. **Control Invariant**: A broken endpoint (failed legitimate control) is an availability/functional bug, not an authorization relaxation.
3. **Identity Invariant**: If Semantic Route Equivalence (SRE) abstains, the operation identity across releases is unproven; no regression can be reported.
4. **Corroboration Invariant**: An intentional policy change requires both code assertion (test) and developer declaration (documentation).
