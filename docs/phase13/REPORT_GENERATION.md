# Security Report Generation Guide (13-Section Multi-Format)
**AUTHLINEAGE Enterprise Authorization Intelligence Platform**  
**Phase 13 Documentation**  

---

## 1. Overview

AuthLineage features a publication-grade, compliance-ready security reporting engine capable of generating reports in PDF, JSON, CSV, and Markdown.

Every generated report adheres strictly to the 13 required audit sections:

1. **Executive Summary**: Project name, framework, total endpoints analyzed, verified regressions, overall risk posture.
2. **Scope & Target Environment**: Target URL, environment type (`local_dev`, `isolated_test`, `authorized_staging`, `benchmark`), non-egress boundary confirmation.
3. **Release Details**: Baseline vs Candidate release versions, commit hashes, tags, and timestamps.
4. **Methodology & Detection Architecture**: SRE AST matching, Effect Oracle witnessing, and 4-class Policy Evolution Triage.
5. **Route Inventory & Structural Changes**: Net change, added, removed, modified, renamed, moved, versioned, nested, and bulk endpoints.
6. **Tested Principals & Permissions**: Configured test personas, roles, and HMAC credential masking status.
7. **Test Scenarios & Probing Matrix**: Developer-defined invariants across read, create, update, delete, list, bulk, and nested operations.
8. **Verified Regressions & Security Relaxations**: Verified broken access control findings with reproduction steps.
9. **Intentional Policy Evolutions**: Legitimate policy hardening (Safe Tightening) and refactorings.
10. **Remediation Recommendations**: Actionable fix guidance for developers.
11. **Audit Trail & Investigation Log**: Operational event history and state transitions.
12. **Limitations & Assumptions**: Non-egress execution boundaries and test fixture scope.
13. **Reproducibility Instructions & Checksums**: CLI command and SHA-256 provenance hash.

---

## 2. Supported Formats

| Format | Content-Type | Destination / Use Case |
| :--- | :--- | :--- |
| **PDF** | `application/pdf` | Publication-ready executive audit document rendered via ReportLab. |
| **JSON** | `application/json` | Machine-readable CI pipeline ingestion and SIEM integration. |
| **CSV** | `text/csv` | Tabular data for compliance tracking and spreadsheet analysis. |
| **Markdown** | `text/markdown` | Pull request comments and developer documentation. |

---

## 3. Export API

```http
POST /api/reports/generate HTTP/1.1
Content-Type: application/json

{
  "type": "project",
  "project_id": "proj-101",
  "format": "pdf",
  "base_release_id": "rel-v1",
  "target_release_id": "rel-v2"
}
```
