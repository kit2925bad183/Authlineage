# Deterministic Next-Step Recommendation Engine

## 1. Overview & Objective
When security engineers or developers encounter broken-access-control regressions, they need actionable guidance on what to do next:
- How urgent is the issue?
- Does it require an immediate circuit breaker or feature-flag disablement?
- Where in the codebase is the guard missing?
- What additional differential probes or database mutation checks are needed?
- How can the fix be verified before promoting to production?

The **Next-Step Recommendation Engine** (`authlineage/intelligence/recommendations.py`) deterministically maps findings to prioritized, evidence-grounded action items.

---

## 2. Action Classification Taxonomy (`ActionCategory`)

| Category | Priority | Trigger Condition | Recommended Action |
| :--- | :---: | :--- | :--- |
| **`IMMEDIATE_CONTAINMENT`** | **P0** | Critical/High Regression on mutating route (`POST`, `PUT`, `DELETE`, `PATCH`) or Risk Score $\ge 70.0$. | Evaluate temporary route gate, feature flag toggle, or circuit breaker to prevent data corruption. |
| **`CODE_LOCALIZATION`** | **P1 / P2** | Finding mapped to route or handler AST node. | Inspect handler in file at specific line number; verify auth decorator chain and tenant scoping. |
| **`EVIDENCE_COLLECTION`** | **P1 / P2** | Evidence Quality audit reports missing effect trace or unassociated principal. | Execute differential effect oracle or attach authenticated test principal profile. |
| **`POLICY_REMEDIATION`** | **P1** | Finding classified as `REGRESSION` or `RELAXATION`. | Implement guard check (e.g. `@login_required`, `@permission_required`) and enforce tenant ID filtering in ORM query. |
| **`REGRESSION_VERIFICATION`** | **P2** | Any active finding. | Provide copyable CLI reproduction command to re-verify HTTP 401/403 restoration after code fix. |

---

## 3. Algorithmic Workflow

```
Finding Record
     │
     ├──> RiskPrioritizer.score_finding()
     └──> EvidenceQualityAssessor.assess_finding()
              │
              ▼
Evaluate Route Method & Resource:
  - Is mutating (POST/PUT/DELETE)?
  - Is risk >= 70 or triage == REGRESSION?
        │
        ├──> [P0] Immediate Containment Recommendation
        ├──> [P1] Code Localization (File, Line, Handler)
        ├──> [P1/P2] Evidence Collection (Missing Dimensions)
        ├──> [P1] Policy Remediation (Guard & Scope Guidance)
        └──> [P2] Regression Verification (CLI Command)
```

---

## 4. API Specification

- **Endpoint**: `GET /api/v1/intelligence/recommendations/{finding_id}`
- **Response Schema**:
  ```json
  {
    "recommendations": [
      {
        "id": "rec-contain-1",
        "category": "IMMEDIATE_CONTAINMENT",
        "priority": "P0_CRITICAL",
        "title": "Evaluate Route Gate or Immediate Circuit Breaker",
        "description": "Finding represents an active authorization regression on state-mutating endpoint 'DELETE /api/v1/accounts/{id}'. Check if endpoint should be gated behind a feature flag or temporarily restricted.",
        "action_type": "manual_inspection",
        "repro_command": null
      },
      {
        "id": "rec-loc-1",
        "category": "CODE_LOCALIZATION",
        "priority": "P1_HIGH",
        "title": "Inspect Authorization Guards in Source AST",
        "description": "Inspect handler 'accounts.delete' in file 'src/views/accounts.py' around line 42. Verify decorators (@login_required, @permission_required), middleware chain, and permissions mapping.",
        "action_type": "code_patch",
        "repro_command": null
      },
      {
        "id": "rec-verify-1",
        "category": "REGRESSION_VERIFICATION",
        "priority": "P2_MEDIUM",
        "title": "Re-run Differential Authorization Analysis",
        "description": "After deploying patch, execute candidate probe to confirm HTTP 401/403 is restored.",
        "action_type": "run_analysis",
        "repro_command": "python -m authlineage.cli analyze --finding-id 85cba6f4"
      }
    ]
  }
  ```

---

## 5. UI Integration
Displayed in the right panel of the **Security Investigation Workspace** (`frontend/src/pages/InvestigationWorkspacePage.tsx`), featuring color-coded priority badges and one-click copyable reproduction commands.
