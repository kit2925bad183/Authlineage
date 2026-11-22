# AuthLineage: Framework Adapter Architecture & Extensibility

**Package:** `authlineage.adapters`  
**Specification Version:** 1.0.0-PROD  
**Document ID:** `docs/ADAPTER_ARCHITECTURE.md`  
**Status:** COMPLETE (Phase 3 Baseline)  

---

## 1. Overview & Architectural Philosophy

Web frameworks employ diverse routing architectures, parameter converter syntaxes, and authentication primitives. A central goal of AuthLineage is to decouple the research engine (SRE, Witness construction, and Policy Triage) from framework-specific routing implementations.

The `authlineage.adapters` subsystem provides:
1. **Decoupled Adapter Protocol:** Common interface (`Adapter`) for route extraction, test identity synthesis, credential login, and health probing.
2. **Pure Route Normalization Engine:** Standalone, deterministic converters (`route_extractor.py`) translating framework-specific route trees into canonical AuthLineage `Route` domain models.
3. **Pluggable Authentication Strategies:** Strategy-pattern interfaces supporting No-Auth, HTTP Basic Auth, Bearer JWTs, and CSRF-protected Cookie sessions.
4. **Principal Management Subsystem:** Safe synthesis of testing personas (owner, unauthorized, cross-tenant, admin) with isolated test credentials.
5. **Capability & Maturity Registry:** Central registry (`AdapterRegistry`) tracking implementation status (`IMPLEMENTED`, `TESTED`, `PARTIALLY_IMPLEMENTED`, `PENDING`) without premature claims of production-readiness.

---

## 2. Adapter Protocol & Contract

Every concrete framework adapter implements the runtime-checkable `Adapter` protocol:

```python
@runtime_checkable
class Adapter(Protocol):
    name: str

    def extract_routes(self, sandbox: Sandbox) -> List[Route]:
        """Discovers application routes from local in-process app or running sandbox."""
        ...

    def create_principal(self, sandbox: Sandbox, label: str) -> Principal:
        """Synthesizes or returns a test principal with the given role label."""
        ...

    def login(self, sandbox: Sandbox, principal: Principal) -> Principal:
        """Authenticates the principal and populates session tokens or cookies."""
        ...

    def health_ok(self, sandbox: Sandbox) -> bool:
        """Polls application readiness and health endpoints."""
        ...
```

---

## 3. Pluggable Authentication Strategies

Authentication mechanisms are decoupled into modular strategy objects inheriting from `AuthenticationStrategy`:
- `NoAuthStrategy`: For public, unauthenticated routes.
- `BasicAuthStrategy`: Verifies HTTP Basic Authentication (`Authorization: Basic base64(user:pass)`).
- `BearerTokenStrategy`: Attaches and verifies Authorization Bearer JWT tokens.
- `CookieSessionStrategy`: Manages CSRF extraction and Django/Flask session cookie persistence (`sessionid`).

---

## 4. Framework Adapter Implementations

### 4.1 Flask Adapter (`FlaskMlflowAdapter`)
- **Introspection Mechanism:** Inspects Werkzeug URL maps (`app.url_map.iter_rules()`).
- **Parameter Syntax:** Normalizes `<int:id>`, `<string:slug>`, `<path:filepath>` to `{id}`, `{slug}`, `{filepath}`.
- **Auto-Method Filtering:** Automatically drops `HEAD` and `OPTIONS` from extracted HTTP methods.
- **Execution Modes:**
  - Local In-Process: Directly inspects local Flask applications or test fixtures without containers.
  - Containerized Sandbox: Executes isolated Python script inside the Docker container to dump MLflow's URL map as JSON.

### 4.2 Django Adapter (`DjangoWagtailAdapter`)
- **Introspection Mechanism:** Recursively traverses Django `urlpatterns` trees across nested `URLResolver` (`include()`) and `URLPattern` instances.
- **Parameter Syntax:** Converts Django path converters (`<int:pk>`, `<slug:slug>`, `<uuid:uid>`) and regex groups (`(?P<id>\d+)`) into canonical `{param}` templates.
- **Method Semantics:** Records method as `ANY` for unconstrained views, or captures specific HTTP verbs.
- **Execution Modes:**
  - Local In-Process: Directly walks `urlpatterns` fixtures.
  - Containerized Sandbox: Executes `manage.py shell` inside Wagtail containers with CSRF-aware session login.

---

## 5. Adapter Registry & Capability Tracking

The central registry ensures transparency and prevents claiming untested capabilities:

```python
from authlineage.adapters import registry, AdapterStatus

# Retrieve registered capabilities
cap = registry.get_capability("flask")
print(cap.status)  # AdapterStatus.TESTED
print(cap.supports_introspection)  # True
```

| Framework | Adapter Name | Status | Introspection? | AST? | Principal Synthesis? |
|---|---|---|:---:|:---:|:---:|
| **Flask** | `flask-mlflow@0.1` | **TESTED** | Yes | Yes | Yes (Basic/Session) |
| **Django** | `django-wagtail@0.1` | **TESTED** | Yes | Yes | Yes (Session/Cookie) |
| **FastAPI** | `fastapi@0.1` | **PARTIALLY_IMPLEMENTED** | Yes | Yes | Planned |
| **Express** | `express@0.1` | **PENDING** | External AST | Yes | Planned |

