# AUTHLINEAGE — SECURITY HARDENING REPORT
**Defense-in-Depth, Tenant Scoping, Rate Limiting & Safe Execution Guarantees**
**Date:** November 2026  
**Status:** IMPLEMENTED & HARDENED  
**Version:** 1.0.0-PROD  

---

## 1. EXECUTIVE SUMMARY

AuthLineage is a specialized security intelligence platform. As a tool designed to analyze and detect broken-access-control regressions, it must adhere to strict internal security standards.

This report documents the security posture, authentication framework, tenant/workspace boundary enforcement, rate limiting, and execution boundary safeguards implemented in Phase 12.

---

## 2. SECURITY THREAT MODEL & MITIGATIONS

| Threat Vector | Potential Impact | AuthLineage Hardening Measure |
| :--- | :--- | :--- |
| **Server-Side Request Forgery (SSRF)** | Probing cloud metadata or internal microservices | `assert_sandbox_host` validates all probe targets against an explicit loopback / RFC 1918 allowlist. Public IPs and `169.254.169.254` immediately fail-closed. |
| **Unauthorized API Access** | Reading proprietary security findings across teams | Role-based access control (RBAC) supporting `VIEWER`, `ENGINEER`, and `ADMIN` roles, authenticated via `al_live_` API tokens with SHA-256 salted hashes. |
| **Cross-Tenant Data Leakage** | Organization A seeing Organization B routes/findings | Multi-workspace scoping via `workspaces` table and `X-Workspace-ID` binding. All database queries isolate projects, analyses, findings, and jobs by tenant workspace. |
| **Credential & Secret Exposure** | Storing plain auth tokens or passwords in test artifacts | `mask_sensitive_data` and recursive `sanitize_evidence_dict` automatically strip bearer tokens, basic auth credentials, cookies, and passwords before persistence. |
| **Denial of Service (DoS)** | Exhausting backend resources with repeated analysis runs | In-memory sliding-window rate limiter per client IP/token (`RateLimiter`) with standard HTTP 429 backoff headers. Async background job runner prevents worker starvation. |
| **Clickjacking / Browser Injection** | Embedding dashboard in malicious iframe or XSS | HTTP defense-in-depth headers: `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy`, `Referrer-Policy: strict-origin-when-cross-origin`. |

---

## 3. ROLE-BASED ACCESS CONTROL (RBAC) MATRIX

| Role | Permissions | Permitted Endpoints |
| :--- | :--- | :--- |
| **VIEWER** | Read-only access to projects, releases, routes, findings, evidence bundles, and reports. | `GET /api/projects`, `GET /api/findings`, `GET /api/evidence/*`, `GET /api/reports/*`, `GET /api/jobs` |
| **ENGINEER** | All Viewer permissions, plus triggering analyses, modifying finding workflow status, adding investigation comments, and onboarding new applications. | `POST /api/analyses`, `POST /api/onboarding/*`, `PATCH /api/findings/<id>`, `POST /api/findings/<id>/comments` |
| **ADMIN** | Full control: managing workspace settings, creating/revoking API keys, running benchmarks, deleting projects, executing database backups and restores. | `POST /api/workspaces/*`, `POST /api/auth/keys`, `POST /api/benchmarks/run`, `POST /api/admin/backup`, `DELETE /api/projects/<id>` |

---

## 4. API TOKEN FORMAT & CRYPTOGRAPHY

AuthLineage API tokens are generated via CSPRNG (`secrets.token_urlsafe(32)`):
- **Format:** `al_live_<32-character-urlsafe-random-bytes>`
- **Storage:** Only the SHA-256 hash `hashlib.sha256(f"{salt}:{raw_key}".encode("utf-8")).hexdigest()` and the non-sensitive key prefix (`al_live_XXXX`) are stored in the `api_keys` table.
- **Expiration:** Configurable TTL in days with automatic database query rejection upon expiry.

---

## 5. NETWORK ISOLATION & PROBE INTEGRITY

All dynamic probing performed by the execution engine and the newly added Onboarding Service enforces:
1. **Host Guard:** Strictly forbids hostnames that resolve to public IPs or metadata endpoints (`169.254.169.254`).
2. **Redirect Validation:** If target returns an HTTP 3xx redirect, the redirect destination is re-evaluated by `assert_sandbox_host` before following; cross-scheme or external redirects immediately abort.
3. **Payload Sanitization:** Authorization headers used for testing canary principals are redacted before any observation is persisted to SQLite or the content-addressed CAS store.

