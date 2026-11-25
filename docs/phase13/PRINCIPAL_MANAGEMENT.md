# Principal & Permission Management Guide
**AUTHLINEAGE Enterprise Authorization Intelligence Platform**  
**Phase 13 Documentation**  

---

## 1. Persona-Based Authorization Testing

AuthLineage assesses authorization by probing endpoints across distinct security personas to model legitimate vs hostile access patterns:

1. **`anonymous`**: Unauthenticated callers sending no credentials, tokens, or session cookies. Used to detect public exposure regressions.
2. **`authenticated_user`**: Standard valid identity with standard user privileges.
3. **`resource_owner`**: Identity that owns the target object (e.g. document author or account owner).
4. **`other_tenant_user`**: Valid identity belonging to an isolated tenant. Used to detect BOLA / IDOR multi-tenant boundary breaches.
5. **`admin`**: Elevated privileged user holding role permissions for global management.
6. **`custom_role`**: Bespoke user-defined role with specific granular permission scopes (e.g. `audit:read`, `billing:export`).

---

## 2. Secret Masking & Redaction Architecture

AuthLineage enforces zero-leakage security boundaries:

- **Storage:** Credential tokens and keys are serialized into `credentials_secret_json`.
- **API Redaction:** Default GET / list endpoints mask sensitive fields with deterministic non-reversible HMAC fingerprints: `[MASKED_HMAC_<sha256_slice>]`.
- **Log Sanitization:** Raw credentials, session IDs, and authorization bearer tokens are scrubbed using regex filter pipelines before persistence in `triage_evidence` or audit logs.
- **Tenant Context Isolation:** Every principal can carry a `tenant_id` which automatically injects `X-Tenant-ID` headers or tenant context cookies during test probes.

---

## 3. API Specification

### Create Principal
```http
POST /api/projects/proj-101/principals HTTP/1.1
Content-Type: application/json

{
  "name": "Acme Admin User",
  "role": "admin",
  "tenant_id": "tenant-corp-a",
  "permissions": ["admin:all", "read:reports"],
  "credentials": {
    "token": "secret_bearer_token_xyz",
    "api_key": "sec_key_443"
  }
}
```

### Validate Principal Probe
```http
POST /api/principals/princ-101/validate HTTP/1.1
Content-Type: application/json
```

**Response:**
```json
{
  "principal_id": "princ-101",
  "name": "Acme Admin User",
  "role": "admin",
  "status": "VALID",
  "has_tenant_isolation": true,
  "tenant_id": "tenant-corp-a",
  "permission_count": 2,
  "headers_preview": {
    "Authorization": "Bearer [REDACTED_BEARER_TOKEN]"
  },
  "messages": ["Bearer token present and configured."]
}
```
