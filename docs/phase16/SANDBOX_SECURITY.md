# AUTHLINEAGE — SANDBOX ISOLATION & HOST SECURITY SPECIFICATION
## Strict Egress Control, SSRF Defenses, Cloud Metadata Protection & Payload Bounds
**Status:** PRODUCTION SPECIFICATION  
**Version:** 1.0.0-ENTERPRISE  
**Scope:** Target Execution Security, Network Perimeters & Safe Probing  

---

## 1. DEFENSE-IN-DEPTH NETWORK BOUNDARY

AuthLineage is designed to probe target web applications across software releases to observe authorization behavior. To prevent attackers from weaponizing AuthLineage into a Server-Side Request Forgery (SSRF) proxy or internal reconnaissance tool, the execution engine enforces strict security boundaries before **every single HTTP request**.

### Pre-Flight Destination Enforcement (`assert_sandbox_host`)
Every candidate target URL must pass the following deterministic validation chain:

1. **Scheme Validation:** Only `http` and `https` schemes are permitted. Schemes such as `file://`, `ftp://`, `gopher://`, `dict://`, or `ldap://` are immediately rejected.
2. **Cloud Metadata IP Rejection:** The destination host and resolved IP are checked against `_FORBIDDEN_HOSTS`. Immediate rejection occurs for:
   - `169.254.169.254` (AWS, GCP, Azure, OpenStack instance metadata)
   - `169.254.170.2` (AWS ECS task metadata)
   - `metadata.google.internal` / `metadata.internal` (GCP metadata)
   - `100.100.100.200` (Alibaba Cloud metadata)
   - `instance-data` (Generic cloud metadata)
   - `0.0.0.0` / `::` (Wildcard and all-interfaces addresses)
3. **DNS Resolution & Private Perimeter:**
   - Hostnames are resolved to IP addresses via `socket.gethostbyname` to prevent DNS name aliasing.
   - The resolved address must be strictly a loopback (`127.0.0.0/8`, `::1`), RFC 1918 private subnet (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), or link-local address.
   - Probing public internet IP addresses is categorically blocked with `UnsafeTargetError`.
4. **DNS Rebinding Guard (`DNSRebindingGuard`):**
   - The global DNS guard pins the first resolved IP for every hostname.
   - If subsequent requests for that hostname resolve to a mutated IP, or an unapproved public IP, `DNSRebindingError` is raised immediately.

---

## 2. REDIRECT SECURITY POLICY

HTTP redirects can be abused to bypass initial URL checks. AuthLineage implements hardened redirect controls (`validate_redirect_target`):

- **Default Stance:** Redirects are disabled by default (`allow_redirects=False`).
- **Scheme Mutation Prohibited:** A redirect cannot escalate protocols (e.g. `http` $\to$ `file`).
- **Independent Destination Re-verification:** If redirects are enabled, every intermediary redirect location is passed through `assert_sandbox_host` before following.
- **Hop Limit:** Enforced maximum redirect depth (default: 3 hops) to prevent redirect loops and amplification.

---

## 3. PAYLOAD & RESOURCE CONSTRAINTS

- **Request Body Threshold:** Maximum 1,048,576 bytes (1 MB) via `check_request_payload_size`.
- **Response Body Threshold:** Maximum 5,242,880 bytes (5 MB).
- **Timeouts:** Connect timeout 3.0s, read timeout 5.0s, total request timeout 10.0s.
- **Fail-Closed Principle:** Any network ambiguity, unresolvable hostname, or timeout immediately raises an exception and aborts probe execution.
