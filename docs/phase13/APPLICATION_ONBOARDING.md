# Application Onboarding & Environment Connection Guide
**AUTHLINEAGE Enterprise Authorization Intelligence Platform**  
**Phase 13 Documentation**  

---

## 1. Overview

AuthLineage provides continuous, non-intrusive broken-access-control detection for modern web applications. Onboarding an application establishes its identity, framework adapter, isolated runtime environment, and route inventory.

## 2. Environment Types

AuthLineage supports four strictly isolated environment profiles:

1. **`local_dev`**: Local loopback instances (`http://127.0.0.1:<port>`). Used by software engineers for pre-commit verification.
2. **`isolated_test`**: Containerized or ephemeral test runners executed in isolated CI networks.
3. **`authorized_staging`**: Pre-production staging instances behind authorized test proxies.
4. **`benchmark`**: Synthetic ground-truth datasets used for statistical evaluation and ablation comparisons.

> [!IMPORTANT]
> Sandbox isolation is strictly enforced via `assert_sandbox_host`. AuthLineage prevents public external network destinations and blocks unauthorized production egress.

---

## 3. Onboarding Workflow

```mermaid
flowchart LR
    A["Target URL & Environment"] --> B["Connectivity Probe (/api/onboarding/probe)"]
    B --> C["Route Discovery (OpenAPI / Introspection)"]
    C --> D["Principal Test Authentication"]
    D --> E["Project Persistence (/api/onboarding/complete)"]
```

### Step 1: Target Connectivity Verification
The prober connects to the target host and validates:
- HTTP responsiveness (latency < 2000ms).
- Host allow-list compliance (127.0.0.1, localhost, private RFC-1918 subnets).
- Framework header signatures (Flask, Django, FastAPI, MLflow, Wagtail).

### Step 2: Route Discovery & Review
Routes are extracted via:
1. Native OpenAPI/Swagger 3.0 specification (`/openapi.json`, `/swagger.json`, `/api/schema/`).
2. Framework route table introspection (`url_map`, `urlpatterns`).
3. Fallback deterministic route crawler.

### Step 3: Test Principal Persona Configuration
Security engineers associate test principals across role boundaries (`anonymous`, `authenticated_user`, `resource_owner`, `other_tenant_user`, `admin`). Sensitive credentials are HMAC-masked and stored with cryptographic salts.

---

## 4. API Specification

### Probe Target
```http
POST /api/onboarding/probe HTTP/1.1
Content-Type: application/json

{
  "target_url": "http://127.0.0.1:8000"
}
```

### Complete Onboarding
```http
POST /api/onboarding/complete HTTP/1.1
Content-Type: application/json

{
  "name": "Billing Service",
  "framework": "Flask",
  "environment_type": "isolated_test",
  "target_url": "http://127.0.0.1:8000",
  "routes": [
    {"method": "GET", "path_template": "/api/v1/invoices"},
    {"method": "POST", "path_template": "/api/v1/invoices/pay"}
  ],
  "principals": [
    {"name": "Alice (Owner)", "role": "resource_owner", "tenant_id": "org-1"}
  ]
}
```

