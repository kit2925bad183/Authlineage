# AUTHLINEAGE — END-TO-END VALIDATION & RESEARCH WORKFLOW (PHASE 9 §11)
## Full Pipeline Execution: Route Extraction, Probing, Oracle Classification, SRE, Triage & Evidence

### 1. Research Workflow Pipeline

The complete end-to-end integration workflow (`scripts/run_integrations.py`) connects all AuthLineage subsystems:

```
[Release A (Vuln)] & [Release B (Fixed)]
         |
         v
[Framework Adapters] ----------> Introspects Werkzeug URLMap / Django urlpatterns
         |
         v
[Route Inventory] -------------> Normalizes path templates ({doc_id}, etc.)
         |
         v
[Principal Manager] -----------> Generates sanitized test principals (Anon, Normal, Tenant A, Tenant B, Admin)
         |
         v
[Live HTTP Prober] ------------> SandboxHttpTarget dispatches authorized & unauthorized probes
         |
         v
[State Snapshot Engine] -------> Captures DB diffs & restores state per probe
         |
         v
[Effect Oracle] ---------------> Classifies ALLOWED_EFFECT vs AUTHZ_DENY vs AUTHN_FAIL
         |
         v
[SRE Engine] ------------------> Maps renamed/versioned endpoints (/v1/admin/settings -> /v2/system/settings)
         |
         v
[Policy Triage] ---------------> Evaluates ACCIDENTAL_REGRESSION vs INTENTIONAL_CHANGE
         |
         v
[Content-Addressed Store] -----> Immutable SHA-256 evidence persistence (experiments/integrations/evidence_store)
         |
         v
[API & UI Dashboard] ----------> Serves structured JSON records to React frontend
```

---

### 2. Empirical Verification Across 4 Real-World Application Suites

| Integration Suite | Application | Framework | Total Tests | Passed | Blocked | Failed | Status |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **Flask Suite** | Acme Document Vault | Flask 3.1.3 | 6 | 6 | 0 | 0 | **`END_TO_END_TESTED`** |
| **Django Suite** | Acme Publisher | Django 5.1.3 | 5 | 5 | 0 | 0 | **`END_TO_END_TESTED`** |
| **MLflow Suite** | MLflow Tracking Server | Flask / MLflow | 3 | 2 | 1 | 0 | **`PARTIALLY_SUPPORTED`** |
| **Wagtail Suite** | Wagtail CMS | Django / Wagtail | 3 | 2 | 1 | 0 | **`PARTIALLY_SUPPORTED`** |
| **Combined** | **All 4 Applications** | — | **17** | **15** | **2** | **0** | **Operational** |

