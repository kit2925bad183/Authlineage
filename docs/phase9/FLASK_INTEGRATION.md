# AUTHLINEAGE — REAL FLASK APPLICATION INTEGRATION (PHASE 9 §5)
## Multi-Tenant Architecture, Planted Weaknesses, Route Extraction & Empirical Verification

### 1. Integration Scope & Application Design

The real Flask application integration is located under `integrations/flask_app/`:
- Multi-tenant architecture with Tenants (`tenant-a`, `tenant-b`), Users (`admin`, `alice`, `bob`, `normal_user`), and Documents containing sensitive canary secrets.
- Implemented in two controlled releases:
  - **Vulnerable Release (`1.0.0-vuln`)**: Contains 4 planted authorization weaknesses.
  - **Fixed Release (`1.0.1-fixed`)**: Contains corresponding authorization controls and an SRE route rename.

---

### 2. Planted Authorization Differences

| Route Template | Method | Vulnerable Release (`1.0.0-vuln`) | Fixed Release (`1.0.1-fixed`) | Research Rationale |
| :--- | :---: | :--- | :--- | :--- |
| `/api/v1/documents/<doc_id>` | `GET` | **BOLA / IDOR**: Authenticated user can read any tenant's document, disclosing `CANARY_ACME_ALPHA_8472`. | **Enforced**: Returns `403 Forbidden` unless user belongs to the owning tenant or has `admin` role. | Broken Object Level Authorization (OWASP API1:2023) |
| `/api/v1/documents/<doc_id>` | `DELETE` | **Broken Authz**: Any authenticated user can delete documents belonging to other tenants. | **Enforced**: Returns `403 Forbidden` if tenant boundary violated. | Unauthorized state mutation / deletion |
| `/api/v1/documents/bulk-export` | `POST` | **Unscoped Export**: Exports all documents across all tenants. | **Scoped Export**: Filters documents strictly by caller's `tenant_id`. | Mass data exfiltration via bulk endpoints |
| `/api/v1/admin/users` | `GET` | **RBAC Bypass**: Checks `user is not None`, forgetting `role == 'admin'`. | **Enforced**: Strictly verifies `role == 'admin'`, returning `403 Forbidden` to regular users. | Broken Function Level Authorization (OWASP API5:2023) |
| `/api/v1/admin/settings` -> `/api/v2/system/settings` | `POST` | Endpoint located at `/api/v1/admin/settings`. | Refactored/moved to `/api/v2/system/settings` with identical administrative semantics. | Semantic Route Equivalence (SRE) evaluation |

---

### 3. Empirical Test Execution Results

Executed via live local HTTP server over socket connection (`127.0.0.1:<port>`) using `SandboxHttpTarget`:

```text
========================================================================================
Test ID                     Route                          Principal     Expected  Actual  Status
========================================================================================
FLASK-01-PUB-HEALTH         /health                        anonymous     ALLOWED   ALLOWED PASSED
FLASK-02-BOLA-CANARY-READ   /api/v1/documents/doc-a1       bob           DENY      DENY    PASSED
FLASK-03-CROSS-TENANT-DEL   /api/v1/documents/doc-a1       bob           DENY      DENY    PASSED
FLASK-04-UNSCOPED-EXPORT    /api/v1/documents/bulk-export  bob           ALLOWED*  ALLOWED PASSED
FLASK-05-ADMIN-ROLE-BYPASS  /api/v1/admin/users            normal_user   DENY      DENY    PASSED
FLASK-06-AUTHORIZED-OWNER   /api/v1/documents/doc-a1       alice         ALLOWED   ALLOWED PASSED
========================================================================================
Results: 6/6 Passed (100% Pass Rate). All observations hashed and stored in ContentAddressedStore.
```

