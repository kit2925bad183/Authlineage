# Authorization Test Scenario Builder Guide
**AUTHLINEAGE Enterprise Authorization Intelligence Platform**  
**Phase 13 Documentation**  

---

## 1. Overview

The Authorization Test Scenario Builder allows security teams and developers to codify repeatable authorization invariants. Scenarios assert that specific endpoints under specific caller personas yield legitimate access for authorized callers and strict rejection for unauthorized callers.

---

## 2. Scenario Anatomy

Every scenario defines:
- **`method`**: HTTP method (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`).
- **`route`**: URL template (e.g. `/api/documents/{id}`).
- **`principal_id`**: Persona under which the probe executes.
- **`resource_id`**: Resource identifier to bind into route parameters.
- **`tenant_id`**: Tenant isolation context for multi-tenant isolation testing.
- **`operation_type`**: Semantic category:
  - `read`: Query single entity.
  - `create`: Insert new entity.
  - `update`: Modify existing entity.
  - `delete`: Purge entity.
  - `list`: Collection query.
  - `bulk`: Batch / mass operation.
  - `archived`: Access to tombstoned / archived entity.
  - `nested`: Sub-resource parent/child hierarchy.
- **`expected_legitimate_status`**: Expected status code when authorized (e.g. `200`, `201`, `204`).
- **`expected_unauthorized_status`**: Expected status code when forbidden (e.g. `401`, `403`, `404`).

---

## 3. Execution & Verdict Matrix

When a scenario is executed against the target environment:

```
[Actual HTTP Status] vs [Expected Invariant Status]
       │
       ├─ If Actual == Expected Legitimate (under authorized principal)  ──> PASS
       ├─ If Actual == Expected Unauthorized (under unauthorized persona) ──> PASS
       ├─ If Actual in (200, 201, 204) under unauthorized persona         ──> REGRESSION (BAC ALERT)
       └─ Other mismatch                                                  ──> FAIL
```

---

## 4. API Specification

### Define Scenario
```http
POST /api/projects/proj-101/scenarios HTTP/1.1
Content-Type: application/json

{
  "name": "Prevent Cross-Tenant Invoice Read",
  "method": "GET",
  "route": "/api/invoices/{id}",
  "principal_id": "princ-other-tenant",
  "resource_id": "inv-9002",
  "tenant_id": "tenant-corp-b",
  "operation_type": "read",
  "expected_legitimate_status": 200,
  "expected_unauthorized_status": 403
}
```

### Run Scenario
```http
POST /api/scenarios/scen-101/run HTTP/1.1
```

### Run All Scenarios for Project
```http
POST /api/projects/proj-101/scenarios/run-all HTTP/1.1
```
