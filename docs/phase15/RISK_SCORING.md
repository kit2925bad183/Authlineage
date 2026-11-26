# Explainable Multi-Factor Authorization Risk Scoring Engine

## 1. Mathematical Model & Core Philosophy

Security triage often assigns static, arbitrary CVSS numbers to authorization regressions without considering observable database effects, cross-tenant isolation breaches, or resource sensitivity.

The **AuthLineage Risk Prioritizer** (`authlineage/intelligence/risk/`) implements a transparent, explainable, 10-factor prioritization score $S \in [0.0, 100.0]$:

$$S = 100 \times \sum_{i=1}^{10} w_i \cdot v_i$$

where $\sum_{i=1}^{10} w_i = 1.0$ and $v_i \in [0.0, 1.0]$.

### CRITICAL INVARIANT
> **Risk prioritization produces an orthogonal, operational urgency metric.**
> **It NEVER modifies, overrides, or weakens the underlying oracle verdict (e.g. `REGRESSION`, `UNCERTAIN`, `INTENDED`).**
> The original triage classification remains immutable.

---

## 2. Factor Definitions & Default Weights

| # | Factor Name | Default Weight ($w_i$) | Value Function ($v_i$) | Description |
| :--- | :--- | :---: | :--- | :--- |
| 1 | `verified_unauthorized_effect` | **0.20** | $1.0$ if regression, $0.5$ if uncertain, $0.1$ otherwise | Observable 200/201/204 where 401/403 was expected. |
| 2 | `cross_tenant_access` | **0.15** | $1.0$ if tenant/org mismatch, $0.0$ otherwise | Lateral boundary breach between organizations. |
| 3 | `unauthorized_mutation` | **0.15** | $1.0$ if DB write occurred, $0.0$ otherwise | Unauthorized persistent state creation, update, or deletion. |
| 4 | `resource_sensitivity` | **0.12** | $1.0$ (critical), $0.75$ (high), $0.5$ (med), $0.25$ (low) | Sensitivity of entity (e.g., billing vs. static asset). |
| 5 | `operation_type` | **0.10** | $1.0$ (DELETE), $0.85$ (BULK), $0.7$ (CREATE), $0.6$ (UPDATE), $0.4$ (READ) | Destructive impact profile of the HTTP operation. |
| 6 | `bulk_operation` | **0.08** | $1.0$ if mass/batch/export, $0.0$ otherwise | Impact amplification via bulk endpoint processing. |
| 7 | `finding_recurrence` | **0.06** | $\min(1.0, 0.35 \times \text{count})$ | Finding recurrence across releases or prior audits. |
| 8 | `data_exposure` | **0.06** | $1.0$ if sensitive payload leaked, $0.15$ otherwise | Unauthorized disclosure of PII, keys, or tokens. |
| 9 | `scope_of_affected_routes` | **0.04** | $\min(1.0, \text{routes} / 5.0)$ | Breadth of routes sharing the vulnerable handler. |
| 10 | `evidence_confidence` | **0.04** | $\text{clamp}(0.2, 1.0, \text{SRE confidence})$ | Statistical certainty of route equivalence & effect. |

---

## 3. Categorical Risk Bands

The numeric score $S \in [0.0, 100.0]$ maps deterministically to standard categorical tiers:
- **`CRITICAL`**: $S \ge 80.0$ (Immediate circuit breaker or hotfix required)
- **`HIGH`**: $60.0 \le S < 80.0$ (P1 remediation priority before next release tag)
- **`MEDIUM`**: $40.0 \le S < 60.0$ (P2 backlog investigation)
- **`LOW`**: $S < 40.0$ (P3 informational or benign observation)

---

## 4. Explainability & Transparent Attribution

Each computed score includes an exact breakdown of factor values, weight configurations, and a natural language explanation identifying the top 3 drivers contributing to the score:
```json
{
  "finding_id": "f-1234",
  "score": 88.5,
  "level": "CRITICAL",
  "risk_category": "CRITICAL",
  "factor_scores": {
    "verified_unauthorized_effect": 1.0,
    "cross_tenant_access": 1.0,
    "unauthorized_mutation": 1.0,
    "resource_sensitivity": 1.0,
    "operation_type": 1.0,
    "bulk_operation": 0.0,
    "finding_recurrence": 0.35,
    "data_exposure": 1.0,
    "scope_of_affected_routes": 0.2,
    "evidence_confidence": 0.95
  },
  "explanation": "Risk score 88.5/100 (CRITICAL). Key drivers: Verified Unauthorized Effect (+20.0 pts), Cross Tenant Access (+15.0 pts), Unauthorized Mutation (+15.0 pts). Original triage verdict: REGRESSION (preserved without alteration)."
}
```

---

## 5. API Endpoints

- **Single Finding Risk**: `GET /api/v1/intelligence/risk/{finding_id}`
- **Batch Risk Scoring**: `POST /api/v1/intelligence/risk/batch`
  ```json
  {
    "finding_ids": ["f-1", "f-2", "f-3"]
  }
  ```
