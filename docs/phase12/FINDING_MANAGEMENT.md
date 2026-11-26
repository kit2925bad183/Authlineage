# AUTHLINEAGE — ACTIONABLE FINDINGS MANAGEMENT & RISK PRIORITIZATION
**Evidence-Backed Risk Scoring, Triaged Lifecycles & Investigation Workflows**
**Date:** November 2026  
**Status:** IMPLEMENTED  
**Version:** 1.0.0-PROD  

---

## 1. PURPOSE & DESIGN PRINCIPLES

In large production codebases, vulnerability scanner noise creates alert fatigue.

AuthLineage resolves this by coupling **Semantic Route Equivalence (SRE)** and **Policy Evolution Triage** to assign deterministic risk scores based on verifiable behavioral evidence rather than arbitrary heuristics.

Every finding tracks:
1. **Mathematical Prioritization Score (0.0 to 100.0)** derived from four weighted parameters.
2. **Explicit Workflow States** (`OPEN` -> `TRIAGED` -> `IN_PROGRESS` -> `RESOLVED` / `FALSE_POSITIVE`).
3. **Collaboration & Note Threads** (`finding_comments` table).
4. **Immutable Audit Trails** (`finding_audit_logs` table).

---

## 2. PRIORITIZATION SCORING FORMULA

$$\text{Priority Score} = \min\Big(100.0, \; W_{\text{severity}} + W_{\text{triage}} + W_{\text{effect}} + W_{\text{confidence}}\Big)$$

### Component Weights

| Component | Category / Value | Weight Points | Rationale |
| :--- | :--- | :---: | :--- |
| **Severity ($W_{\text{severity}}$)** | `CRITICAL`<br/>`HIGH`<br/>`MEDIUM`<br/>`LOW`<br/>`INFO` | 40.0<br/>30.0<br/>20.0<br/>10.0<br/>5.0 | Initial impact assessment of affected asset. |
| **Triage Outcome ($W_{\text{triage}}$)** | `REGRESSION`<br/>`UNCERTAIN`<br/>`INTENDED`<br/>`NO_RELAXATION` | 30.0<br/>15.0<br/>0.0<br/>0.0 | Confirmed regressions get maximum points; intended policy updates receive zero points. |
| **Observable Effect ($W_{\text{effect}}$)** | `STATE_MUTATION`<br/>`SENSITIVE_READ`<br/>`METADATA_READ`<br/>`PURE_ALLOW`<br/>`NO_EFFECT` | 20.0<br/>15.0<br/>10.0<br/>5.0<br/>0.0 | Actual side-effect captured by oracle (data modification is prioritized over pure reads). |
| **Witness Confidence ($W_{\text{confidence}}$)** | $\text{confidence} \in [0.0, 1.0]$ | $\text{confidence} \times 10.0$ | Dynamic execution reliability and canary uniqueness. |

### Priority Tiers
- **CRITICAL:** Score $\ge 80.0$ (Immediate blocker for release deployment)
- **HIGH:** Score $60.0 \le \text{Score} < 80.0$ (High priority sprint remediation)
- **MEDIUM:** Score $35.0 \le \text{Score} < 60.0$ (Scheduled security fix)
- **LOW:** Score $< 35.0$ (Informational or low risk finding)

---

## 3. FINDING LIFECYCLE & AUDIT TRAIL

```mermaid
stateDiagram-v2
    [*] --> OPEN: Ingested from Analysis
    OPEN --> TRIAGED: Engineer reviews witness & triage proof
    TRIAGED --> IN_PROGRESS: Ticket assigned to development team
    IN_PROGRESS --> RESOLVED: Fix verified in new release
    OPEN --> FALSE_POSITIVE: Marking as expected behavior with rationale
    TRIAGED --> FALSE_POSITIVE: Marking as expected behavior
    RESOLVED --> [*]
    FALSE_POSITIVE --> [*]
```

### API Endpoints
- `PATCH /api/findings/<id>`: Update status, priority score override, and notes.
- `POST /api/findings/<id>/comments`: Add investigation notes.
- `GET /api/findings/<id>/comments`: Retrieve chronological comments.
- `GET /api/findings/<id>/audit`: Retrieve immutable state transition audit log.

