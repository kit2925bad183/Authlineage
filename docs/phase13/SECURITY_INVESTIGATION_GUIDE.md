# Security Investigation & Finding Lifecycle Guide
**AUTHLINEAGE Enterprise Authorization Intelligence Platform**  
**Phase 13 Documentation**  

---

## 1. Finding Lifecycle

Every authorization anomaly discovered by AuthLineage undergoes a rigorous, audit-logged lifecycle:

```
[ NEW ] ───> [ UNDER_INVESTIGATION ] ───> [ CONFIRMED ] ───> [ ASSIGNED ] ───> [ RESOLVED ]
   │
   ├───────────────────> [ FALSE_POSITIVE ] (with evidence rationale)
   └───────────────────> [ ACCEPTED_RISK ]  (with SecOps sign-off)
```

### Lifecycle Status Definitions

- **`NEW`**: Automatically ingested finding pending initial review.
- **`UNDER_INVESTIGATION`**: An analyst or developer is validating reproduction steps or investigating the policy context.
- **`CONFIRMED`**: Verified broken access control regression.
- **`ASSIGNED`**: Routed to service team with remediation advice.
- **`RESOLVED`**: Policy patch applied and verified via re-probing.
- **`FALSE_POSITIVE`**: Rejected finding due to verified external authorization layer (e.g. API Gateway check).
- **`ACCEPTED_RISK`**: Deliberate public or open endpoint approved by SecOps.

---

## 2. Investigation Features

### Evidence Inspection
Every finding links to immutable evidence artifacts stored in `triage_evidence`:
- Baseline and candidate HTTP status codes.
- Response body diffs.
- Database mutation witness proofs.
- AST handler equivalence scores.

### Finding Comments & Collaboration
Engineers can append comments, tag colleagues, and attach reproduction notes via:
```http
POST /api/findings/f-101/comments HTTP/1.1
Content-Type: application/json

{
  "author": "sec_lead",
  "comment_text": "Verified that decorator @require_tenant_id was inadvertently removed in PR #114."
}
```

### Audit Trail
All state transitions record actor, timestamp, previous status, and new status in `finding_audit_logs`.
