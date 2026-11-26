# Security and safety rules for AuthLineage

AuthLineage sends authorization probes, including requests that **modify or delete data**. These
rules are mandatory for every contributor and every experiment.

1. **Never probe a production system or any deployment you do not own.** Probes run only against
   applications built by AuthLineage itself in local Docker containers.
2. **Sandbox network:** application containers run on a Docker network created with `--internal`
   (no outbound traffic). Gate G2 records an egress test for every started release.
3. **Image builds are offline:** wheels are downloaded on the host into a hashed wheelhouse
   (`scripts/prepare_wheelhouse.sh`); `docker build --network none` installs only from it.
4. **No real credentials.** Test accounts and secrets are generated per run, are test-only, and are
   never committed. Runtime secrets are passed with `docker run -e`, not baked into images.
5. **Destructive probes** (POST/PUT/PATCH/DELETE) are allowed only inside the sandbox, on a restored
   snapshot (enforced from Stage 3 onwards by the executor's host allow-list; NOT YET IMPLEMENTED).
6. **Responsible disclosure:** if a check finds a problem in a *current* release that is not already
   public, stop, have two authors verify it, report it privately through the project's security policy
   (e.g. GitHub private vulnerability reporting), and wait 90 days by default before describing it.
   Synthetic or injected regressions are never reported upstream.
7. **Third-party datasets** without a licence are kept in a git-ignored local cache and are never
   redistributed (see `docs/DATASET_PROVENANCE.md`).
8. **Enterprise Platform Hardening (v1.0.0-rc1)**:
   - User credentials hashed using PBKDF2-HMAC-SHA256 (600,000 iterations).
   - Multi-tenant workspace data segregation with 5-tier RBAC (`SUPERADMIN`, `ADMIN`, `SECURITY_ENGINEER`, `DEVELOPER`, `AUDITOR`).
   - CSRF protection on mutating state endpoints, progressive login lockout (5 failed attempts = 15m lockout), and cryptographic session invalidation.
   - For complete threat model and validation audit, see [docs/phase17/FINAL_SECURITY_VALIDATION.md](file:///c:/AUTHLINEAGE.APP/docs/phase17/FINAL_SECURITY_VALIDATION.md).

## Reporting Vulnerabilities
If you discover a security vulnerability within AuthLineage itself, please report it responsibly to `security@authlineage.org`. Do not file public GitHub issues for unpatched vulnerabilities.
