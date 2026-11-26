# AUTHLINEAGE — APPLICATION ONBOARDING WORKFLOW
**Automated Target Probing, Framework Discovery, Route Extraction & Baseline Establishment**
**Date:** November 2026  
**Status:** IMPLEMENTED  
**Version:** 1.0.0-PROD  

---

## 1. OBJECTIVE

The Onboarding Workflow allows security engineers to connect any web application running in a local or staging sandbox environment to AuthLineage.

The wizard guides the user through four progressive verification steps:
1. **Target Specification & Connectivity Probe:** Validates loopback/sandbox boundaries (`assert_sandbox_host`) and measures latency.
2. **Framework Detection & Route Introspection:** Detects Flask, Django, FastAPI, Express, or WSGI headers, and extracts routes via OpenAPI or heuristic endpoints.
3. **Principal & Credential Verification:** Tests authenticating as test users (anonymous, basic auth, bearer token, cookie session).
4. **Baseline Ingestion & Project Creation:** Persists the project, baseline release, and extracted routes into SQLite.

---

## 2. STEP-BY-STEP WORKFLOW

```mermaid
flowchart TD
    Step1["Step 1: Target Probe<br/>POST /api/onboarding/probe"] --> VerifyHost{"Host in Sandbox?<br/>(Loopback / RFC 1918)"}
    VerifyHost -- No --> Abort["HTTP 400 Refusal<br/>(Fail-Closed SSRF Guard)"]
    VerifyHost -- Yes --> Step2["Step 2: Route Discovery<br/>POST /api/onboarding/introspect"]
    Step2 --> Step3["Step 3: Principal Test<br/>POST /api/onboarding/principals/verify"]
    Step3 --> Step4["Step 4: Complete Onboarding<br/>POST /api/onboarding/complete"]
    Step4 --> ProjectReady["Project Created &<br/>Initial Baseline Ready"]
```

---

## 3. ONBOARDING API SPECIFICATION

### 3.1 Target Probe
- **Endpoint:** `POST /api/onboarding/probe`
- **Request:**
  ```json
  {
    "target_url": "http://127.0.0.1:8000"
  }
  ```
- **Response:**
  ```json
  {
    "reachable": true,
    "target_url": "http://127.0.0.1:8000",
    "tcp_connected": true,
    "http_status": 200,
    "detected_framework": "flask",
    "latency_ms": 4.12
  }
  ```

### 3.2 Route Introspection
- **Endpoint:** `POST /api/onboarding/introspect`
- **Request:**
  ```json
  {
    "target_url": "http://127.0.0.1:8000",
    "openapi_path": "/openapi.json"
  }
  ```
- **Response:**
  ```json
  {
    "routes": [
      {"method": "GET", "path_template": "/api/documents", "handler": "list_docs", "confidence": 1.0, "source": "openapi_introspection"},
      {"method": "POST", "path_template": "/api/documents", "handler": "create_doc", "confidence": 1.0, "source": "openapi_introspection"}
    ]
  }
  ```

### 3.3 Principal Verification
- **Endpoint:** `POST /api/onboarding/principals/verify`
- **Request:**
  ```json
  {
    "target_url": "http://127.0.0.1:8000",
    "probe_path": "/api/documents",
    "auth_kind": "bearer",
    "credentials": {"token": "user-test-token-123"}
  }
  ```
- **Response:**
  ```json
  {
    "success": true,
    "status_code": 200,
    "auth_confirmed": true,
    "message": "Principal authenticated successfully with HTTP 200"
  }
  ```

### 3.4 Complete Onboarding
- **Endpoint:** `POST /api/onboarding/complete`
- **Request:**
  ```json
  {
    "name": "Payments Service",
    "slug": "payments-svc",
    "framework": "flask",
    "target_url": "http://127.0.0.1:8000",
    "version": "v1.0.0",
    "routes": [...]
  }
  ```
- **Response:**
  ```json
  {
    "project_id": "proj-b83f12a1",
    "release_id": "rel-99c2d110",
    "name": "Payments Service",
    "routes_count": 8,
    "status": "ready"
  }
  ```

