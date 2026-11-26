# Cross-Release Authorization Intelligence Engine

## 1. Overview & Purpose
In production software architectures, broken-access-control (BAC) vulnerabilities rarely occur in isolation. Instead, they typically arise from authorization guard drift, refactored handler routes, decorator omissions during framework upgrades, and intermittent policy toggles across successive release cycles.

The **Cross-Release Authorization Intelligence Engine** (`authlineage/intelligence/cross_release.py`) provides longitudinal security analysis across multiple application versions ($N \ge 2$). It identifies security regressions, recurring design ambiguities, and authorization policy churn before releases reach production.

---

## 2. Longitudinal Analysis Capabilities

### 2.1 High-Churn Endpoint Detection
Endpoints that undergo frequent handler replacements, decorator rewrites, or parameter modifications exhibit an elevated statistical probability of authorization regressions.
- **Grouping Key**: `(HTTP Method, Path Template)`
- **Churn Metric**:
  $$\text{Churn}(\text{route}) = \text{Distinct Handlers}(\text{route}) \ge 2 \quad \text{or} \quad \text{Releases Count}(\text{route}) \ge 3$$
- **Enrichment**: Extracts resource entity tokens (e.g. `/api/v1/billing/invoices` $\to$ `billing`) to group endpoints into domain-level risk clusters.

### 2.2 Authorization Guard Flips
A *guard flip* occurs when an endpoint transitions across releases between enforced authorization (`HTTP 401/403`, `SAFE_TIGHTENING`, `INTENDED`) and relaxed/broken states (`HTTP 200/204`, `REGRESSION`):
$$\text{GuardFlip}(\text{route}) \iff \exists i < j < k : \text{Verdict}(R_i) \neq \text{Verdict}(R_j) \land \text{Verdict}(R_j) \neq \text{Verdict}(R_k)$$
Guard flips often indicate:
- Feature branch merge conflicts where decorators were accidentally removed.
- Temporary debugging bypasses committed directly to release tags.
- Disagreement between engineering teams regarding route access requirements.

### 2.3 Repeated Broken-Access-Control Regressions
Tracks endpoints that experience authorization regressions in $\ge 2$ release intervals:
- Flags persistent flaws where developer patches proved insufficient.
- Provides first-seen, latest-seen timestamps and complete release version lineage.

### 2.4 Recurring Uncertain Triage Outcomes
Surfaces endpoints where automated differential analysis repeatedly yielded `UNCERTAIN`, `INSUFFICIENT_EVIDENCE`, or `ABSTAIN`:
- Identifies endpoints with non-deterministic responses, external third-party dependencies, or missing authenticated test principals.
- Recommends concrete evidence collection actions to achieve deterministic triage.

### 2.5 Reopened / Regressive Resurfacing Findings
Detects findings that were formally marked as `RESOLVED` or `FIXED` in earlier releases but resurfaced as active regressions in candidate builds.

---

## 3. Data Flow & Algorithmic Workflow

```
[Project Releases R_1..R_N]
        │
        ▼
[Fetch Ordered Releases & Mapped Routes]
        │
        ├──> Route Evolution Mapping: (method, path) -> [handlers across releases]
        │         └──> Identifies High Churn Routes
        │
        ├──> Findings History Grouping: (route) -> [triage outcomes across releases]
        │         ├──> Guard Flips Detection (REGRESSION <-> SAFE)
        │         ├──> Repeated Regressions Detection
        │         ├──> Recurring Uncertain Classification Detection
        │         └──> Reopened Regression Resurfacing
        │
        └──> Resource Entity Aggregation
                  └──> Domain-Level Risk Clustering (billing, auth, users, admin)
```

---

## 4. API Specification

- **Endpoint**: `GET /api/v1/intelligence/cross-release`
- **Query Parameters**:
  - `project_id` (required): UUID of the target project.
- **Response Schema**:
  ```json
  {
    "project_id": "proj-uuid",
    "release_count": 3,
    "churn_routes": [
      {
        "method": "POST",
        "path_template": "/api/v1/billing/charge",
        "releases_count": 3,
        "distinct_handlers": ["billing.v1", "billing.v2"],
        "resource": "billing",
        "occurrences": [...]
      }
    ],
    "guard_flips": [
      {
        "route": "POST /api/v1/billing/charge",
        "path_template": "/api/v1/billing/charge",
        "flips_count": 2,
        "transition_sequence": ["SAFE", "REGRESSION", "INTENDED"],
        "observation": "Authorization policy toggled across releases (SAFE -> REGRESSION -> INTENDED)",
        "finding_uids": ["finding-1", "finding-2"]
      }
    ],
    "repeated_regressions": [...],
    "recurring_uncertain": [...],
    "reopened_findings": [...]
  }
  ```

---

## 5. Verification & Acceptance
All cross-release analysis behaviors are validated via `tests/acceptance/phase15/test_phase15_cross_release.py`:
- 1-release guard check returns informational status without crashing.
- Multi-release churn detection and handler transition tracking verified.
- Guard flips accurately recognized and sequenced.
