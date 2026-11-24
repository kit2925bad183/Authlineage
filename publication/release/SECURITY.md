# AUTHLINEAGE — SECURITY POLICY AND SANDBOX GUIDELINES

### 1. Security Model and Containment Guarantees

AuthLineage executes potentially mutative dynamic security probes against application release targets. To prevent accidental denial-of-service, data destruction, or network escape, the execution engine enforces strict containment invariants:

1. **Host Allowlisting & Private IP Enclosure**:
   - `SandboxHttpTarget` strictly dispatches probes to explicitly allowlisted loopback addresses (`127.0.0.1`, `localhost`).
   - Public internet IP ranges and non-routable destinations are blocked immediately (`UnsafeHostError`).
2. **Cloud Metadata Rejection**:
   - Prohibits all access to instance metadata endpoints (`169.254.169.254`, `169.254.170.2`, `metadata.google.internal`), eliminating Server-Side Request Forgery (SSRF) escalation risks.
3. **DNS Rebinding Guard**:
   - `DNSRebindingGuard` tracks host-to-IP resolutions and detects any dynamic IP mutation between resolution and HTTP dispatch, raising `DNSRebindingError`.
4. **Strict Redirect Boundary Enforcement**:
   - HTTP redirects are disabled by default (`follow_redirects=False`). When enabled, every redirect hop is independently re-validated against allowlists, port limits, and protocol schemes.
5. **Credential Masking**:
   - All `Authorization`, `Cookie`, `X-Api-Key`, and bearer token headers are redacted via regex prior to evidence storage.
6. **Fail-Closed State Isolation**:
   - If database restoration verification fails, `DatabaseSnapshotManager.is_unsafe` locks the engine, halting probe dispatch.

### 2. Reporting Vulnerabilities

If you discover a security vulnerability within the AuthLineage framework itself, please submit an issue to the maintainers at `security@authlineage.local`.

