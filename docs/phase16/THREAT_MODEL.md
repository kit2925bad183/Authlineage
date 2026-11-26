# AUTHLINEAGE — ENTERPRISE SECURITY THREAT MODEL
## STRIDE Forensic Threat Analysis, Attack Scenarios, Controls & Mitigation Verification
**Status:** COMPLETE THREAT MODEL  
**Version:** 1.0.0-ENTERPRISE  
**Scope:** Architecture, Attack Surface, Tenant Isolation & Sandbox Security  

---

## 1. THREAT MODELING METHODOLOGY

This threat model applies the STRIDE methodology (Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege) to evaluate AuthLineage's attack surface in enterprise environments.

*(Disclaimer: This internal forensic threat analysis was conducted by the software engineering team to guide security hardening. No claim of an external, third-party independent security audit is made).*

---

## 2. STRIDE THREAT ASSESSMENT MATRIX

### T1: SSRF via Target Application Probing (Server-Side Request Forgery)
- **Category:** Information Disclosure / Elevation of Privilege
- **Threat:** An adversary inputs a malicious target URL pointing to cloud metadata services (`169.254.169.254`), internal cluster services, or private infrastructure to exfiltrate IAM credentials or probe internal networks.
- **Attack Scenario:** Attacker configures application target URL as `http://169.254.169.254/latest/meta-data/iam/security-credentials/admin-role` and triggers route onboarding.
- **Existing Control:** `assert_sandbox_host` validates scheme, explicitly checks `_FORBIDDEN_HOSTS` (metadata IPs, `0.0.0.0`, `::`), resolves hostname to IP, verifies loopback / RFC 1918 private subnet, and tracks DNS rebinding via `DNSRebindingGuard`.
- **Remaining Risk:** Misconfigured local private services running on allowable RFC 1918 addresses without authentication.
- **Mitigation:** Deploy execution containers on dedicated `internal: true` Docker bridge networks with strict egress firewalls.
- **Verification Test:** `tests/acceptance/phase16/test_phase16_sandbox_security.py::test_reject_cloud_metadata_endpoints`.

---

### T2: Cross-Workspace Tenant Data Leakage
- **Category:** Information Disclosure / Elevation of Privilege
- **Threat:** An authenticated user in Tenant Workspace A attempts to inspect, modify, or delete applications, releases, findings, or evidence belonging to Tenant Workspace B.
- **Attack Scenario:** Attacker in Workspace A discovers finding UID `find-xyz` belonging to Workspace B and requests `GET /api/findings/find-xyz` or sets header `X-Workspace-ID: ws-beta`.
- **Existing Control:** Backend RBAC and tenant scoping in `get_current_user()` and query parameter binding. When `X-Workspace-ID` is passed, the backend checks `workspace_members` table; non-members are rejected.
- **Remaining Risk:** Unscoped legacy endpoints omitting explicit `workspace_id = ?` WHERE clauses.
- **Mitigation:** Audit and enforce tenant scoping across 100% of REST handlers; maintain regression test fixtures verifying foreign tenant rejection.
- **Verification Test:** `tests/acceptance/phase16/test_phase16_rbac_and_isolation.py::test_cross_workspace_scoping_and_isolation`.

---

### T3: Credential & Token Exfiltration from Evidence Logs
- **Category:** Information Disclosure
- **Threat:** Real application authorization probes capture HTTP headers or response bodies containing active session tokens, Bearer keys, or passwords. These secrets could be exfiltrated through report exports or stored evidence inspection.
- **Attack Scenario:** Attacker gains read-only `VIEWER` access to exported differential reports and reads unmasked authorization tokens.
- **Existing Control:** `redact_headers` replaces sensitive headers (`Authorization`, `Cookie`, `X-API-Key`) with `[REDACTED]`. `sanitize_evidence_dict` and `mask_sensitive_data` recursively scrub JSON and string payloads.
- **Remaining Risk:** Non-standard secret field names (e.g. `user_master_cred`) not matching heuristic redaction regexes.
- **Mitigation:** Use synthetic test canaries for all integration benchmarks; configure automated secret scanner in CI/CD pipeline.
- **Verification Test:** `tests/security/test_security_bounds.py::test_token_and_secret_masking`.

---

### T4: Brute Force Password Guessing & Credential Stuffing
- **Category:** Spoofing
- **Threat:** Automated bot attacks against `/api/v1/auth/login` to compromise user accounts.
- **Attack Scenario:** Attacker issues thousands of dictionary password guesses against `analyst@enterprise.io`.
- **Existing Control:** Sliding-window `LoginTracker` records failed attempts. Reaching 5 consecutive failures triggers an automatic 15-minute account lockout (`AUTHLINEAGE_LOCKOUT_DURATION=900`). In addition, global IP rate limiter caps requests at 500 per minute.
- **Remaining Risk:** Distributed credential stuffing attacks rotating across hundreds of egress IPs.
- **Mitigation:** Integrate MFA/WebAuthn in future phases; deploy Cloudflare / WAF with automated IP reputation filtering.
- **Verification Test:** `tests/acceptance/phase16/test_phase16_auth_and_sessions.py::test_account_lockout_on_consecutive_failures`.

---

### T5: Cross-Site Request Forgery (CSRF) on Administrative APIs
- **Category:** Tampering
- **Threat:** An attacker lures a logged-in enterprise administrator to a malicious webpage that triggers background requests to AuthLineage (e.g. adding a rogue admin member or triggering backups).
- **Attack Scenario:** Phishing page executes `fetch('http://authlineage.corp/api/v1/workspaces/ws-prod/members', { method: 'POST', credentials: 'include' })`.
- **Existing Control:** Cookie configured with `SameSite=Lax`. Furthermore, `require_csrf` middleware validates `X-CSRF-Token` header on state-modifying requests (`POST`, `PUT`, `DELETE`).
- **Remaining Risk:** Subdomain cookie tossing in shared enterprise domain environments.
- **Mitigation:** Enforce origin checking via `Host` and `Origin` headers; host AuthLineage on an isolated domain.
- **Verification Test:** `tests/acceptance/phase16/test_phase16_auth_and_sessions.py::test_login_success_and_session_lifecycle`.

---

### T6: Background Worker Denial of Service via Stuck Tasks
- **Category:** Denial of Service
- **Threat:** An adversary submits complex bisection localization tasks or infinite-loop probes that consume all worker threads, preventing legitimate security analyses from running.
- **Attack Scenario:** Attacker submits a task against a slow HTTP endpoint that hangs indefinitely.
- **Existing Control:** Hardened connect (3s) and read (5s) socket timeouts. Background jobs enforce a 300-second maximum duration (`timeout_seconds=300`). The `reap_stale_jobs()` daemon automatically marks orphaned tasks as `TIMEOUT`.
- **Remaining Risk:** Worker pool saturation if max concurrency limits are set too high for available CPU cores.
- **Mitigation:** Horizontal worker scaling using dedicated worker containers and Redis task queue.
- **Verification Test:** `tests/acceptance/phase16/test_phase16_jobs_reliability.py::test_stale_job_timeout_reaping`.
