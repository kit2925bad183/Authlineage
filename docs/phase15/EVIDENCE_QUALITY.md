# Evidence Quality & Completeness Audit Engine

## 1. Objective & Audit Imperative
In security research and commercial compliance audits (e.g. SOC2, ISO 27001), declaring that an authorization regression exists requires reproducible, tamper-resistant proof. Findings supported only by vague assertions or synthetic assertions fail to withstand forensic scrutiny.

The **Evidence Quality Assessor** (`authlineage/intelligence/evidence_quality.py`) evaluates security findings across **9 objective audit dimensions**, quantifying evidentiary completeness and audit readiness.

### CRITICAL INVARIANT
> **Evidence Quality scoring measures the transparency, completeness, and auditability of the evidence.**
> **It NEVER alters, overrides, or weakens the finding's underlying triage classification.**
> A regression with missing evidence remains a regression, but is flagged as requiring additional probe capture before formal sign-off.

---

## 2. The 9 Audit Dimensions

| # | Dimension Name | Max Points | Audit Verification Criteria | Remediation Recommendation |
| :--- | :--- | :---: | :--- | :--- |
| 1 | **Baseline Completeness** | **15 pts** | Baseline probe execution recorded with explicit HTTP status code, headers, or response. | Re-run baseline probe or import baseline release capture. |
| 2 | **Candidate Completeness** | **15 pts** | Candidate dynamic HTTP probe captured with actual status code and response payload. | Execute HTTP probe against candidate release endpoint. |
| 3 | **Principal Context** | **10 pts** | Test principal identity, role, tenant ID, and credentials documented. | Attach test principal profile used during probe. |
| 4 | **Effect Traceability** | **15 pts** | Observable database mutation, session change, or verified non-effect captured by oracle. | Run effect verification probe to capture database mutation traces. |
| 5 | **Route Localization** | **10 pts** | Source code file path, line number, or handler AST node identified. | Map finding to AST route node using static analyzer. |
| 6 | **Differential Verification** | **15 pts** | Demonstrable behavioral divergence between baseline and candidate (e.g. 403 vs 200). | Execute differential replay comparing candidate against baseline. |
| 7 | **Reproducibility Assurance** | **10 pts** | Concrete HTTP request template, parameters, and deterministic reproduction instructions. | Store complete HTTP request template and query parameters. |
| 8 | **Classification Justification** | **5 pts** | Clear narrative explaining why the observed differential constitutes unauthorized access. | Add narrative description explaining the security impact. |
| 9 | **Evidence Tamper-Resistance** | **5 pts** | Evidence records include immutable timestamps and cryptographic content hashes. | Ensure all evidence items record creation timestamps and hashes. |

**Total Score Range**: $0.0 \text{ to } 100.0 \text{ points}$.

---

## 3. Quality Bands & Audit Readiness Gating

- **`HIGH`**: Score $\ge 80.0$ (Complete, defensible evidence package).
- **`MEDIUM`**: $50.0 \le \text{Score} < 80.0$ (Core differential demonstrated; minor context gaps).
- **`LOW`**: $25.0 \le \text{Score} < 50.0$ (Significant evidentiary gaps; unverified effects).
- **`INSUFFICIENT`**: Score $< 25.0$ (Sparse or uncorroborated finding record).

### Audit Readiness Condition
$$\text{IsAuditReady} \iff \text{OverallScore} \ge 70.0 \land \text{DifferentialVerification.Passed}$$

---

## 4. Evidence Formal Reviews

The system supports peer review and formal sign-off via the `evidence_reviews` table:
- Review Statuses: `VERIFIED`, `DISPUTED`, `NEEDS_MORE_EVIDENCE`.
- Tracks reviewer email, verification notes, and immutable timestamps.

---

## 5. API Specification

- **Endpoint**: `GET /api/v1/intelligence/evidence-quality/{finding_id}`
- **Response Schema**:
  ```json
  {
    "finding_id": "finding-uuid",
    "overall_score": 85.0,
    "quality_band": "HIGH",
    "is_audit_ready": true,
    "dimensions": {
      "baseline_completeness": {
        "name": "Baseline Completeness",
        "score": 15.0,
        "max_score": 15.0,
        "passed": true,
        "details": "Baseline execution status 401 recorded."
      },
      "route_localization": {
        "name": "Route Localization",
        "score": 10.0,
        "max_score": 10.0,
        "passed": true,
        "details": "Mapped to src/views/billing.py:42"
      }
    },
    "missing_items": [],
    "remediation_recommendations": [],
    "total_evidence_count": 2,
    "review_status": "VERIFIED"
  }
  ```
