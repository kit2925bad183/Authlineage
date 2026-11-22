# AuthLineage: Security Architecture & Operational Boundaries

**Platform:** AuthLineage (Authorization Regression Intelligence Platform)  
**Document ID:** `docs/SECURITY_ARCHITECTURE.md`  
**Version:** 1.0.0-PROD  
**Status:** COMPLETE (Phase 1 Baseline)  

---

## 1. Security Philosophy & The Non-Egress Mandate

AuthLineage is an authorization vulnerability research and regression detection engine. Because it autonomously synthesizes attack payloads, executes probes, and analyzes privilege boundaries, it must be subject to rigorous, non-bypassable architectural controls.

**Fundamental Operational Rule:**  
AuthLineage must **NEVER** transmit security probes, authentication tokens, or test requests to external, third-party, or unauthorized systems. Every probe must terminate strictly on local, in-process, or sandboxed environments isolated from the public Internet.

---

## 2. Core Security Controls

### 2.1 Per-Request Destination Validation (`assert_sandbox_host`)
Every network probe transmitted via `SandboxHttpTarget` must pass the `assert_sandbox_host(url)` validator located in `authlineage/security/guard.py` before any socket is allocated.

```python
def assert_sandbox_host(url: str) -> None:
    """Pre-flight destination validation.
    
    Raises UnsafeTargetError if destination is public, non-loopback,
    or matches cloud metadata IP (169.254.169.254).
    """
```

**Allow-Listed Destination Classes:**
1. **Loopback Addresses:** `127.0.0.1`, `localhost`, `::1`
2. **RFC 1918 Private Ranges:**
   - `10.0.0.0/8`
   - `172.16.0.0/12`
   - `192.168.0.0/16`
3. **Internal Docker Networks:** Design-allocated bridge addresses isolated via `--network none` or internal bridges without default gateways.

**Explicitly Blocked Destinations:**
- **Cloud Metadata Endpoints:** `169.254.169.254`, `metadata.google.internal`, `100.100.100.200`
- **All Public IPv4 & IPv6 Addresses:** Any routable IP outside private ranges immediately triggers `UnsafeTargetError`.
- **DNS Rebinding Protection:** The destination hostname is resolved to its numeric IP address at inspection time, and the socket connects directly to the validated IP to prevent DNS rebinding attacks.

### 2.2 In-Process WSGI Execution Tier
For controlled evaluation and benchmark execution, AuthLineage bypasses network sockets entirely:
- Employs the Werkzeug / Flask in-process test client (`InProcessTarget`).
- Request and response buffers are held entirely in Python process memory.
- Network latency is eliminated, and inadvertent packet leakage to external interfaces is physically impossible.

### 2.3 No-Egress Docker Sandboxing
When evaluating containerized applications (e.g., MLflow, Wagtail):
- Containers run on an internal, user-defined Docker bridge created with `--internal` or `--network none`.
- Docker containers have no default gateway to the external WAN.
- All dependencies are supplied offline via pre-hashed wheelhouses; containers cannot download arbitrary packages at runtime.

### 2.4 Credential & Secret Protection (`mask_sensitive_data`)
Application tokens, bearer headers, session IDs, and canary secrets must never be leaked into persistent database tables, log files, or UI responses.
- **Redaction Engine:** `authlineage/security/guard.py:mask_sensitive_data()` replaces credentials with deterministic, non-reversible tokens:
  - `Authorization: Bearer <secret>` $\rightarrow$ `Authorization: Bearer [REDACTED_TOKEN_16CHARS]`
  - `Cookie: session=<id>` $\rightarrow$ `Cookie: session=[MASKED_SESSION_ID]`
  - Canaries: `canary_sec_...` $\rightarrow$ `canary_sec_...[8chars]`
- **In-Memory Volatility:** Raw attacker tokens exist solely during ephemeral probe dispatch and are wiped prior to database persistence.

### 2.5 Evidence Integrity via Content-Addressed Storage (CAS)
- Forensic evidence records (HTTP request headers, response bodies, SQL state deltas) are serialized to canonical JSON (sorted keys, UNIX line endings).
- The SHA-256 cryptographic hash of the canonical byte string determines the storage path: `data/evidence/<sha256>.json`.
- Modifying any evidence record alters its hash, immediately invalidating the relational reference in `authlineage.db` and flagging a tampering alert.

### 2.6 Comprehensive Audit Trail Logging
All platform actions are permanently logged in the `audit_logs` table:
- Timestamp (UTC ISO 8601)
- Operator Identity (User ID or Automated Script)
- Action Name (e.g., `TRIGGER_ANALYSIS`, `RUN_BENCHMARK`, `EXPORT_REPORT`)
- Target System Identifier
- Originating IP Address (`127.0.0.1` in local mode)
- Status Outcome (`SUCCESS`, `BLOCKED_UNSAFE_HOST`, `FAILED`)

### 2.7 Cross-Site Request Forgery (CSRF) & Input Validation
- **Input Validation:** Every API endpoint validates payloads using Pydantic models with strict typing, regex path constraints, and boundary checks.
- **CSRF Defense:** The Flask REST API requires custom headers (`Content-Type: application/json` and `X-Requested-With`) on all state-modifying requests (`POST`, `PUT`, `DELETE`), preventing simple cross-origin browser form submissions.

---

## 3. Threat Model & Countermeasures

| Threat Description | Attacker Capability | Impact | Implemented Countermeasure |
|---|---|---|---|
| **SSRF via Probing Engine** | Malicious user configures external URL as target | Unauthorized probing of cloud APIs or metadata | Strict `assert_sandbox_host` pre-flight IP resolution and validation |
| **Credential Exfiltration** | Attacker reads stored database or exported report | Exposure of valid bearer tokens or user passwords | `mask_sensitive_data` redaction + password hashing with salt |
| **Evidence Tampering** | Manipulating probe results to claim false vulnerability | Fraudulent research claims or compliance bypass | SHA-256 Content-Addressed Storage verification |
| **Concurrent State Poisoning** | Destructive probe alters database for subsequent probe | Cascading false positives or corrupted test runs | Mandatory Snapshot $\rightarrow$ Probe $\rightarrow$ Diff $\rightarrow$ Restore cycle |
| **SQL Injection in Storage** | User injects SQL payload in project or route name | Unauthorized database read/write | Parameterized queries exclusively across all SQLite managers |

