# AUTHLINEAGE — AUDIT LOGGING & PROVENANCE SPECIFICATION
## Tamper-Evident Security Event Trails, Identity Attribution & Audit API
**Status:** PRODUCTION SPECIFICATION  
**Version:** 1.0.0-ENTERPRISE  
**Scope:** Security Audit Trail, Compliance & Provenance Tracking  

---

## 1. AUDIT TRAIL ARCHITECTURE

AuthLineage maintains an immutable, append-only operational audit log in the database table `audit_logs` ([`authlineage/security/audit.py`](file:///c:/AUTHLINEAGE.APP/authlineage/security/audit.py)). Every security-relevant operator action, authentication attempt, workspace change, and analysis execution is persistently recorded.

### Event Schema
| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | `INTEGER PRIMARY KEY` | Auto-incrementing sequential identifier |
| `timestamp` | `TEXT` | UTC ISO 8601 timestamp (`_utcnow()`) |
| `operator` | `TEXT` | Authenticated email address or API key prefix |
| `action` | `TEXT` | Structured verb representing the operation |
| `resource_type` | `TEXT` | Type of entity affected (`workspace`, `user`, `finding`, `backup`, `analysis`) |
| `resource_id` | `TEXT` | Unique identifier of the target resource |
| `workspace_id` | `TEXT` | Scoped tenant ID |
| `outcome` | `TEXT` | Result status (`SUCCESS` or `FAILED`) |
| `ip_address` | `TEXT` | Client remote IP address |
| `user_id` | `TEXT` | Unique user UUID |
| `details_json` | `TEXT` | Contextual JSON metadata (sanitized, zero secrets) |

---

## 2. AUDITED ACTION TAXONOMY

The audit engine records events across key categories:

1. **Authentication & Identity:**
   - `USER_REGISTERED`: New account creation with initial workspace.
   - `USER_LOGIN_SUCCESS`: Successful authentication and session issuance.
   - `USER_LOGIN_FAILED`: Failed credentials with client IP and remaining attempt counter.
   - `USER_LOGOUT`: Session revocation and token invalidation.
2. **Workspace & Team Management:**
   - `MEMBER_ADDED_OR_UPDATED`: User invited or role modified.
   - `MEMBER_REMOVED`: User revoked from workspace.
   - `WORKSPACE_CREATED`: New tenant creation.
3. **Security Operations & Analysis:**
   - `ANALYSIS_STARTED`: Probe execution triggered across releases.
   - `FINDING_TRIAGED`: Policy shift categorized by analyst.
   - `EVIDENCE_REVIEWED`: Finding verified or challenged.
   - `JOB_RETRIED`: Dead-letter task requeued.
4. **Disaster Recovery & System:**
   - `BACKUP_CREATED`: Hot backup snapshot archived.
   - `DISASTER_RECOVERY_TEST`: End-to-end recovery verification executed.

---

## 3. AUDIT QUERY API

Authorized administrators can query the audit log via:
`GET /api/v1/audit-logs?workspace_id=...&action=...&operator=...&limit=50&offset=0`

Supports pagination, action filtering, operator text search, and strict workspace isolation.
