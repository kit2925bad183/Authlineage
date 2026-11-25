# Release Comparison Workflow Guide
**AUTHLINEAGE Enterprise Authorization Intelligence Platform**  
**Phase 13 Documentation**  

---

## 1. Overview

The Release Comparison workflow provides security engineers and developers with an automated, two-panel comparative audit between two software releases (Baseline vs Candidate). It calculates both structural endpoint mutations and behavioral authorization divergences.

---

## 2. Structural Route Mutation Analysis

When comparing routes between Baseline Release $R_B$ and Candidate Release $R_C$, endpoints are partitioned into 9 structural categories:

| Mutation Category | Identification Rule | Operational Significance |
| :--- | :--- | :--- |
| **`added`** | Route in $R_C$ with no match in $R_B$ | New attack surface requiring access control verification. |
| **`removed`** | Route in $R_B$ not present in $R_C$ | Deprecated endpoint; verifies no orphaned authorization states. |
| **`modified`** | Same path template & method; handler or parameters altered | Implementation update; potential site of logic errors. |
| **`renamed`** | Different path name; high token & AST handler similarity | Refactored route; SRE binds candidate to historical baseline. |
| **`moved`** | Path prefix relocated (e.g. `/v1/users` &rarr; `/api/v2/users`) | Architectural rearrangement; checks route-level middleware. |
| **`versioned`** | Explicit API version increment (e.g. `/v1/` &rarr; `/v2/`) | Version migration; validates backward-compatibility policies. |
| **`nested`** | Multi-segment sub-resource hierarchy (e.g. `/users/{id}/orders/{oid}`) | Potential BOLA / IDOR vulnerability hotspot. |
| **`bulk`** | Mass or batch endpoint (e.g. `/batch`, `/bulk`, `/export-all`) | Potential mass data exfiltration vector. |
| **`duplicate`** | Multiple routes bound to the same handler | Aliased access paths requiring equivalent authorization enforcement. |

---

## 3. Behavioral Access Control Divergences

For every mapped endpoint, AuthLineage probes the route under distinct security personas and classifies policy changes:

1. **`REGRESSION`**: An endpoint previously restricted to privileged users or owners is now accessible to unauthenticated or cross-tenant users.
2. **`SAFE_TIGHTENING`**: Legitimate policy hardening where previously open or loose access is restricted.
3. **`SAFE_REFACTORING`**: Code refactoring or route renaming where authorization semantics and permission checks remain invariant.
4. **`INTENTIONAL_EVOLUTION`**: An intended access policy change verified through PR rationale or policy triage evidence.

---

## 4. API Endpoint

```http
POST /api/releases/compare HTTP/1.1
Content-Type: application/json

{
  "base_release_id": "rel-v1.0.0",
  "target_release_id": "rel-v2.0.0"
}
```

### Sample Response
```json
{
  "base_release": { "id": "rel-v1.0.0", "version": "1.0.0", "route_count": 42 },
  "target_release": { "id": "rel-v2.0.0", "version": "2.0.0", "route_count": 46 },
  "structural_summary": {
    "net_change": 4,
    "added_count": 6,
    "removed_count": 2,
    "modified_count": 3,
    "versioned_count": 4,
    "nested_count": 12,
    "bulk_count": 3
  },
  "behavioral_summary": {
    "regressions": 0,
    "safe_tightenings": 2,
    "safe_refactorings": 4,
    "intentional_evolutions": 1
  }
}
```
