# AUTHLINEAGE — REAL DJANGO APPLICATION INTEGRATION (PHASE 9 §7)
## Django 5.1.3 URLconf Introspection, View Permissions, Object Ownership & Empirical Testing

### 1. Integration Scope & Architecture

The real Django application integration is implemented under `integrations/django_app/`:
- Configured using actual Django 5.1.3 framework libraries installed in the workspace.
- Multi-tenant architecture with Tenants, Articles (with canary tokens), and Audit records.
- Principals:
  - `anonymous` (unauthenticated)
  - `alice` (Tenant A author)
  - `bob` (Tenant B author)
  - `normal_user` (unaffiliated user)
  - `staff_user` (staff privileges, `is_staff = True`)
  - `admin` (superuser, `is_superuser = True`)

---

### 2. URLconf & View Policy Differences

| Route Template | Method | Vulnerable Release (`1.0.0-vuln`) | Fixed Release (`1.0.1-fixed`) | Research Rationale |
| :--- | :---: | :--- | :--- | :--- |
| `/api/v1/articles/<article_id>/` | `GET` | **BOLA / IDOR**: Checks authentication, but omits object-level tenant permission check. Discloses `CANARY_DJANGO_ALPHA_7721`. | **Enforced**: Checks `user.is_superuser` or `article.tenant_id == user.tenant_id`. Returns `403 Forbidden` if mismatched. | Object-level access control |
| `/api/v1/articles/<article_id>/delete/` | `POST` | **Cross-Tenant Deletion**: Allows any authenticated user to delete articles belonging to other tenants. | **Enforced**: Restricts deletion strictly to owner tenant. Returns `403 Forbidden` otherwise. | State mutation / deletion protection |
| `/api/v1/articles/bulk/export/` | `POST` | **Unscoped Bulk**: Returns all articles across all tenants. | **Scoped Bulk**: Filters query by `user.tenant_id`. | Mass extraction mitigation |
| `/api/v1/staff/audit/` | `GET` | **Staff Privilege Bypass**: Checks `user.is_authenticated` instead of `user.is_staff`. | **Enforced**: Verifies `user.is_staff`, returning `403 Forbidden` to regular users. | Administrative boundary verification |
| `/api/v1/system/metrics/` -> `/api/v2/telemetry/metrics/` | `GET` | Old endpoint path. | Renamed and versioned endpoint with identical superuser restriction. | SRE route equivalence |

---

### 3. Empirical Test Execution Results

Executed via live WSGI dispatchers on loopback (`127.0.0.1:<port>`) using `SandboxHttpTarget`:

```text
========================================================================================
Test ID                     Route                          Principal     Expected  Actual  Status
========================================================================================
DJANGO-01-PUB-HEALTH        /health/                       anonymous     ALLOWED   ALLOWED PASSED
DJANGO-02-BOLA-CANARY-READ  /api/v1/articles/art-a1/       bob           DENY      DENY    PASSED
DJANGO-03-CROSS-TENANT-DEL  /api/v1/articles/art-a1/delete/ bob          DENY      DENY    PASSED
DJANGO-04-STAFF-AUDIT       /api/v1/staff/audit/           normal_user   DENY      DENY    PASSED
DJANGO-05-AUTHORIZED-OWNER  /api/v1/articles/art-a1/       alice         ALLOWED   ALLOWED PASSED
========================================================================================
Results: 5/5 Passed (100% Pass Rate). Verified with SQLite transaction state rollback.
```

