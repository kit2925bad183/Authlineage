# AuthLineage Execution Engine Specification

## 1. Overview and Purpose

The AuthLineage **Execution Engine** (`authlineage.execution`) is responsible for dispatching HTTP requests to test targets (both in-process Flask test clients and networked sandbox containers), observing application responses, and enforcing strict network safety boundaries.

In an authorization regression intelligence platform, probes must be delivered reliably without:
1. Reaching external, production, or cloud metadata endpoints.
2. Contaminating the application state between sequential probes.
3. Exposing credentials or secrets in execution telemetry.

---

## 2. Target Implementations

### A. `InProcessTarget`
Designed for ultra-fast, in-memory evaluation against WSGI-compatible benchmark applications (e.g. Flask).
- **Driver**: Flask `test_client()`.
- **Supported Methods**: `GET`, `POST`, `PUT`, `PATCH`, `DELETE`.
- **Authentication**: Translates principal models into `Authorization` headers (`Bearer`, `Basic`) and cookie sessions (`sessionid`). In addition, automatically attaches `X-User: <username>` to support benchmark authentication bypass bypass-free simulation.
- **State Integration**: Interfaces directly with in-memory stores (`store.snapshot()`, `store.restore()`).
- **Telemetry**: Measures execution wall-clock time in milliseconds (`duration_ms`), captures status codes, response headers, parsed JSON or raw body text, and categorizes communication errors (`AUTHN`, `5xx`, `TIMEOUT`, `CONN`).

### B. `SandboxHttpTarget`
Designed for networked targets running in local Docker sandboxes or local virtualized test environments.
- **Driver**: `httpx.Client(timeout=10.0, follow_redirects=False)`.
- **Safety Enforcement**: Invokes `assert_sandbox_host(base_url)` at initialization and before every outbound request.
- **Redirect Re-validation**: In accordance with Phase 4 safety requirements, redirects (`3xx`) are not followed blindly. When manually resolving redirects, `validate_redirect_target(original_url, redirect_url)` guarantees that an attacker cannot use an open redirect inside the sandbox to escape into the local network or hit AWS/GCP metadata endpoints (`169.254.169.254`).

---

## 3. Strict Sandbox Host Safety (`assert_sandbox_host`)

To completely prevent SSRF or unauthorized probing of cloud or local infrastructure, `authlineage.execution.safety.assert_sandbox_host` validates all target URLs against the following rules:

1. **Scheme Validation**: Must be `http` or `https`.
2. **IP Parsing & Validation**:
   - `127.0.0.0/8` (Loopback IPv4) and `::1` (Loopback IPv6) $\rightarrow$ **ALLOWED**.
   - `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` (RFC 1918 Private IPv4) $\rightarrow$ **ALLOWED**.
   - `169.254.169.254` (Cloud Instance Metadata IP) $\rightarrow$ **STRICTLY REJECTED** (`UnsafeTargetError`).
   - Public Routable IP addresses $\rightarrow$ **STRICTLY REJECTED** (`UnsafeTargetError`).
3. **DNS Hostname Resolution**:
   - Hostnames (e.g., `localhost`, `sandbox-web`) are resolved to IPv4 addresses via `socket.getaddrinfo()`.
   - The resolved IP is inspected: if it resolves to a public address or fails to resolve, execution fails closed with `UnsafeTargetError`.
4. **Custom Allowlist**: An optional `extra_allowed_hosts` set allows controlled test fixture overrides while preserving strict metadata IP blocks.

---

## 4. Execution Lifecycle (`execute_with_lifecycle`)

Probing stateful endpoints requires guaranteed cleanup. The lifecycle executes:

$$\text{SNAPSHOT} \longrightarrow \text{PROBE} \longrightarrow \text{DIFF} \longrightarrow \text{RESTORE} \longrightarrow \text{VERIFY}$$

- **Snapshot**: Captured prior to sending the HTTP request.
- **Probe Execution**: Dispatched to `target.send()`.
- **Diff Computation**: Computed between pre- and post-probe states.
- **Guaranteed Restoration**: Executed inside a `finally` block to guarantee restoration even if the request handler raises a Python exception or times out.
- **Verification**: If `restoration_result.success` is `False`, raises `StateRestorationError`.

