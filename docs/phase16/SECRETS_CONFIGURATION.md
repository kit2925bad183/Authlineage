# AUTHLINEAGE — SECRETS & CONFIGURATION MANAGEMENT
## Enterprise Secret Hygiene, Environment Isolation & Startup Verification
**Status:** PRODUCTION SPECIFICATION  
**Version:** 1.0.0-ENTERPRISE  
**Scope:** Secret Handling, Environment Variables & In-Memory Redaction  

---

## 1. CENTRALIZED CONFIGURATION SYSTEM

All operational parameters are managed through typed dataclass configuration ([`authlineage/config.py`](file:///c:/AUTHLINEAGE.APP/authlineage/config.py)), which ingests environment variables and provides sensible defaults for local development.

### Startup Validation
When `AUTHLINEAGE_ENV=production` is active, `config.validate()` performs safety verification:
1. `AUTHLINEAGE_SECRET_KEY` must be set and contain $\ge 32$ characters of cryptographically strong entropy. Using default development keys halts process startup with a fatal error.
2. `AUTHLINEAGE_SECRET_SALT` must be customized with an enterprise salt.
3. `AUTHLINEAGE_ENFORCE_AUTH` must be set to `true`.

---

## 2. SECRETS HYGIENE IN EVIDENCE & TELEMETRY

AuthLineage analyzes authorization probes that naturally exchange credentials (session tokens, basic auth credentials, bearer tokens). To prevent sensitive secret leakage into persistent databases, evidence files, or UI dashboards:

1. **Header Redaction:** Request and response headers containing tokens (`Authorization`, `Cookie`, `X-API-Key`, `Set-Cookie`, `SessionID`) are scrubbed by `redact_headers` into `[REDACTED]`.
2. **Body Secret Masking:** Response bodies and witness JSON structures are recursively inspected by `sanitize_evidence_dict` and `mask_sensitive_data`, replacing password fields, private keys, and session cookies with masked tokens.
3. **No Secrets in Frontend Bundles:** The React single-page application is compiled with zero baked-in API keys, secrets, or administrative credentials.
4. **No Secrets in Source Control:** `.gitignore` excludes `.env`, `authlineage.db`, evidence archives, and backup snapshots. An `.env.example` file is provided with placeholder values only.
