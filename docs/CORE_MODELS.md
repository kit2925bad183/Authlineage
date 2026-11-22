# AuthLineage: Core Domain Models Specification

**Package:** `authlineage.core`  
**Specification Version:** 1.0.0-PROD  
**Document ID:** `docs/CORE_MODELS.md`  
**Status:** COMPLETE (Phase 2 Baseline)  

---

## 1. Overview & Design Principles

The `authlineage.core` package provides the foundational domain models for the AuthLineage authorization regression intelligence platform. Implemented using **Pydantic v2**, these models provide:
- **Strict Structural Typing & Validation:** All field assignments, type conversions, range checks, and regex formats are strictly validated.
- **Deterministic Content Addressing:** Models provide `.sha256()` methods backed by `authlineage.core.hashing:sha256_json` for reproducible integrity verification.
- **Credential & Secret Protection:** Sensitive values (passwords, tokens, canaries) are protected against accidental leakage into debug logs, terminal representations, or plain-text JSON dumps.
- **Framework Independence:** Decoupled from Flask, Django, SQLite, Docker, or external network infrastructure.

---

## 2. Model Specifications

### 2.1 `Provenance` Model
Tracks the cryptographic, repository, and operational origin of every finding, record, and analysis step.

```python
class Provenance(BaseModel):
    tool_commit: Optional[str] = None          # 7-40 hex SHA of authlineage repository
    app_repo: Optional[str] = None             # Git URL or local path of target app
    app_commit: Optional[str] = None           # 7-40 hex SHA or tag ref (e.g. v1.0.0)
    image_id: Optional[str] = None             # SHA-256 digest of Docker image (if containerized)
    adapter: Optional[str] = None              # Name and version of framework adapter (e.g. flask@3.1)
    config_sha256: Optional[str] = None        # SHA-256 hash of configuration file
    created_at: str = Field(...)               # UTC ISO 8601 timestamp with timezone (+00:00)
    operator: Optional[str] = None             # Operator identity or automated task runner
```

**Validation & Invariants:**
- `tool_commit` and `app_commit`: Validated by `validate_commit_sha`. Must match either 7-40 hexadecimal characters or a sanitized git ref (`v[0-9]...`), rejecting dangerous shell characters.
- `created_at`: Validated by `validate_timezone_timestamp`. Must be a valid ISO 8601 string containing explicit timezone information (`+00:00` or `Z`). Naive timestamps are rejected.
- Immutability: Configured with `frozen=True` and `extra="forbid"`.

---

### 2.2 `Release` Model
Represents one concrete, versioned release of an application under evaluation.

```python
class Release(BaseModel):
    app: str                                   # Application identifier (e.g. "document-service")
    framework: str                             # Framework name ("flask", "django", "fastapi")
    version: str                               # Version string ("1.0.0", "2.1.0-rc1")
    tag: str                                   # Git tag associated with release ("v1.0.0")
    role: ReleaseRole                          # vulnerable, fixed, intermediate, later
    repo: str = ""                             # Git repository clone path or remote URL
    image_tag: Optional[str] = None            # Local docker tag (if containerized)
    image_id: Optional[str] = None             # Docker image ID (if built)
    port: int = 5000                           # Target port (1 to 65535)
    health_path: str = "/health"               # HTTP path for readiness probing
    run_env: Dict[str, str] = Field(...)       # Non-sensitive runtime environment variables
    provenance: Provenance = Field(...)        # Provenance audit block
```

**Validation & Invariants:**
- `app`, `version`, `tag`: Must be non-empty, non-whitespace strings.
- `port`: Validated by `validate_port`. Must be an integer between `1` and `65535`.
- `role`: Converted and validated against `ReleaseRole` enum (`vulnerable`, `fixed`, `intermediate`, `later`). Invalid strings raise `InvalidReleaseError`.
- Deterministic Hashing: `release.sha256()` produces a SHA-256 hash of its canonical JSON representation.

---

### 2.3 `Sandbox` Model
Encapsulates an isolated execution target for security probing.

```python
class Sandbox(BaseModel):
    sandbox_id: str                            # Unique identifier (e.g. "sbx-20261122140000")
    release_id: Optional[str] = None           # Reference to associated release
    container_name: Optional[str] = None       # Container name (if Docker-backed)
    release: Optional[Release] = None          # Embedded release object (if available)
    host: str = "127.0.0.1"                    # Loopback or private host IP
    port: int = 5000                           # Target port
    network_mode: NetworkMode = NetworkMode.INTERNAL # internal, none, bridge, host
    allowed_hosts: List[str] = [...]           # Strict allowlist of permitted destinations
    no_egress: bool = True                     # Enforcement flag ensuring zero egress
    container_id: Optional[str] = None         # Docker container ID
    ip: Optional[str] = None                   # Network IP address
    base_url: Optional[str] = None             # Target URL (e.g. "http://127.0.0.1:5000")
    network: str = "al-sandbox"                # Isolated network bridge name
    status: SandboxStatus = INITIALIZED        # initialized, starting, healthy, stopped, failed
    created_at: str = Field(...)               # UTC ISO 8601 timestamp
```

**Validation & Invariants:**
- `allowed_hosts`: Validated by `validate_allowed_hosts`. Rejects public Internet IP addresses (e.g., `8.8.8.8`) and cloud metadata endpoints (`169.254.169.254`). Empty lists are rejected.
- Default Safety: `no_egress` defaults to `True`, and `host` defaults to loopback `127.0.0.1`.

---

### 2.4 `Route` Model
Represents an HTTP endpoint discovered via runtime introspection or static AST extraction.

```python
class Route(BaseModel):
    method: str                                # HTTP method (GET, POST, PUT, DELETE, PATCH)
    path_template: str                         # Normalized URL template (e.g. "/api/docs/{id}")
    handler: Optional[str] = None              # Fully qualified handler function symbol
    param_roles: Dict[str, Union[ParamRole, str]] # Semantic roles of parameters (obj_id, etc.)
    source: RouteSource = INTROSPECTION        # introspection, openapi, crawl, ast
    confidence: float = 1.0                    # Extraction confidence (0.0 to 1.0)
    raw: Dict[str, Any] = Field(...)           # Framework-specific raw metadata
```

**Validation & Invariants:**
- `method`: Normalized to uppercase via `normalize_http_method`. Rejects invalid HTTP verbs.
- `path_template`: Normalized via `normalize_path_template`. Converts Flask/Werkzeug syntax (`<int:id>`, `<id>`) to `{id}`, eliminates redundant slashes (`//api///docs/` $\rightarrow$ `/api/docs`), and removes trailing slashes.
- `confidence`: Validated by `validate_confidence`. Must be a float between `0.0` and `1.0`.
- Identity Key: `.key()` returns `f"{self.method.upper()} {self.path_template}"`.

---

### 2.5 `Principal` Model
Represents a testing persona or authenticated principal used during authorization probes.

```python
class Principal(BaseModel):
    label: str                                 # e.g. "owner", "same-tenant", "attacker", "anonymous"
    username: Optional[str] = None             # Test username
    secret: Optional[str] = None               # Test password or canary secret
    auth_kind: AuthKind = AuthKind.NONE        # none, basic, cookie, bearer
    token: Optional[str] = None                # Bearer JWT or API key
    extra: Dict[str, Any] = Field(...)         # Additional principal metadata
```

**Security & Credential Redaction:**
- String Representations (`__repr__` and `__str__`): `secret` and `token` are masked as `"[REDACTED]"`.
- `safe_dict()`: Returns a dictionary where `secret` is replaced with `"[REDACTED_SECRET]"` and `token` with `"[REDACTED_TOKEN]"`.
- Never use ordinary serialization to dump live secrets to log files or reports.

