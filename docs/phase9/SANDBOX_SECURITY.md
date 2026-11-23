# AUTHLINEAGE — SANDBOX SECURITY & EXECUTION HARDENING (PHASE 9 §4)
## Egress Prevention, DNS-Rebinding Defense, Redirect Protection & Secret Masking

### 1. Security Architecture

The execution engine (`authlineage/execution/`) provides strict boundary enforcement to guarantee that authorization probes cannot cause unauthorized external traffic, be redirected to public infrastructure, leak sensitive test tokens, or cause denial-of-service on local environments.

```
+-----------------------------------------------------------------------------------+
|                            AUTHLINEAGE EXECUTION TARGET                           |
|                                                                                   |
|  [Probe Request]                                                                  |
|        |                                                                          |
|        v                                                                          |
|  [SecurityConfig Check] -----> Max probes ceiling / Request size / Rate limit     |
|        |                                                                          |
|        v                                                                          |
|  [assert_sandbox_host] -------> Scheme check (http/https only)                    |
|        |                ------> Hostname allow-list                               |
|        |                ------> Forbidden metadata IPs (169.254.169.254, etc.)    |
|        |                ------> IP literal check (Private/Loopback only)          |
|        |                ------> Pre-flight DNS resolution                         |
|        |                ------> DNSRebindingGuard (Pin IP, detect mutations)      |
|        |                ------> Port restriction validation                       |
|        v                                                                          |
|  [Live HTTP Dispatch] --------> Disallow redirects by default                     |
|        |                ------> If enabled: validate_redirect_target per hop      |
|        v                                                                          |
|  [Response Inspection] -------> Truncate if response body > 5 MB                  |
|        |                                                                          |
|        v                                                                          |
|  [Redaction Engine] ----------> Mask Authorization, Cookie, Token, Secret headers |
|        |                                                                          |
|        v                                                                          |
|  [Observation Output] --------> Clean, safe, reproducible evidence record        |
+-----------------------------------------------------------------------------------+
```

---

### 2. Implemented Defense Controls

#### 2.1 Host & Network Allow-List
- The HTTP executor rejects all public IP literals and unapproved domains (`UnsafeTargetError`).
- Permitted address spaces:
  - Loopback (`127.0.0.1`, `::1`, `localhost`)
  - RFC 1918 Private networks (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`)
  - Link-local addresses (`169.254.0.0/16` excluding metadata IPs)
- Prohibited cloud metadata hosts rejected immediately:
  - `169.254.169.254`, `169.254.170.2` (AWS/Azure)
  - `metadata.google.internal`, `metadata.internal` (GCP)
  - `100.100.100.200` (Alibaba Cloud)
  - `instance-data`

#### 2.2 DNS-Rebinding Defense (`DNSRebindingGuard`)
- Resolves domain names to IP literals before connection initiation.
- Tracks resolved IPs in a thread-safe pin directory.
- Re-checks on subsequent probes: if a hostname mutates from a local IP to a public or unapproved address, it immediately raises `DNSRebindingError`.

#### 2.3 Strict Redirect Protection
- HTTP redirects are disabled by default (`follow_redirects=False`).
- When explicitly enabled:
  - Each redirect event hook re-validates the destination URL independently using `validate_redirect_target()`.
  - Redirect depth is capped (`max_redirects = 3`).
  - Cross-scheme redirects (e.g. `http` -> `file://`, `ftp://`) are rejected with `RedirectSecurityError`.

#### 2.4 Request & Response Controls
- Connection timeout: 3.0s
- Read timeout: 5.0s
- Total pool timeout: 10.0s
- Maximum request payload size: 1 MB (`PayloadSizeExceededError`)
- Maximum response body size: 5 MB (truncated with notification marker)
- Rate limiting: minimum 5ms spacing between probes
- Probe budget cap: `max_probes` enforcement (`MaxProbesExceededError`)

#### 2.5 Credential & Evidence Redaction
- Before writing observations or persisting evidence to disk, sensitive header values are masked with `[REDACTED]`:
  - `Authorization`
  - `Cookie` / `Set-Cookie`
  - `X-Api-Key` / `Api-Key`
  - `Token` / `X-Auth-Token`
  - `Secret` / `Session` / `SessionId`

