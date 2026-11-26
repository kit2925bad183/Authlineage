# AuthLineage: Authorization Regression Intelligence Platform
> **Detect. Trace. Verify. Explain.**
> **Release Candidate**: v1.0.0-rc1 (Phase 17 Validated)

AuthLineage is a research-grade security intelligence platform designed to systematically identify **authorization regressions across software releases**.

It detects situations where:
- A broken access control (BAC) vulnerability was fixed in an earlier release.
- A subsequent release accidentally re-exposes the vulnerability.
- A protected endpoint is renamed, moved to a versioned path (e.g. `/api/v2/...`), duplicated, or bypassed via a bulk batch endpoint (e.g. `/api/docs/bulk_get`).
- An archived or legacy resource state bypasses the original authorization guard.

AuthLineage decouples route equivalence discovery from attack success, evaluates policy triage using ordered evidence rules, and establishes deterministic, audit-grade proof of access control invariants.

---

## Architecture Overview

```
                      +---------------------------------------+
                      |       React 19 + TypeScript UI        |
                      |   (Vite + Tailwind CSS + Recharts)    |
                      +-------------------+-------------------+
                                          |
                                HTTP / REST API
                                          |
                      +-------------------v-------------------+
                      |         Flask 3.1 REST API            |
                      |  - Pydantic Validation                |
                      |  - Host Guard (No-Egress Sandbox)     |
                      +-------------------+-------------------+
                                          |
                 +------------------------+------------------------+
                 |                                                 |
+----------------v----------------+               +----------------v----------------+
|    Application & Services       |               |    Persistent SQLite & CAS      |
| - Project & Release Service     |               | - authlineage.db (WAL Mode)     |
| - Analysis Orchestration Service|               | - Content-Addressed JSON Records|
| - Benchmark Runner Service      |               | - Exported Reports (CSV/JSON/MD)|
| - Report Generation Service     |               +---------------------------------+
+----------------+----------------+
                 |
+----------------v------------------------------------------------------------------+
|                             Research Engine Pipeline                              |
|  1. Witness Constructor (Flip-set isolation via execution)                        |
|  2. Semantic Route Equivalence (SRE: Hard constraints e1/e2/e5/e6, Soft score e4) |
|  3. Policy Evolution Triage (Deterministic rule hierarchy R1-R5)                  |
|  4. Effect Oracle & Independent SqlCheck (Canary disclosure & state mutation diff)|
|  5. Bisection Localization (Logarithmic search with honest ambiguous intervals)   |
+-----------------------------------------------------------------------------------+
```

---

## Functional Modules

- **Module A — Overview Dashboard**: Executive security metrics, confirmed regression tallies, intended evolution counts, uncertain findings, and system health status.
- **Module B — Project Management**: Repository registration, framework adapter mapping (Flask, Django, FastAPI, Express), and release topology tracking.
- **Module C — Release Management**: Chronological release catalog tracking vulnerable baselines, fixed references, intermediate states, and later candidate releases.
- **Module D — Route Inventory**: URL map introspection with normalized parameter templates (`{param}`), handler symbols, HTTP methods, and parameter roles.
- **Module E — Authorization Analysis**: 11-stage automated analysis workflow orchestrating target deployment, witness generation, controlled probing, SRE matching, and triage.
- **Module F — Semantic Route Equivalence (SRE)**: Evaluates method compatibility ($e_1$), resource identity binding ($e_2$), effect kind ($e_5$), transition class ($e_6$), and schema similarity ($e_4$) using legitimate principals only.
- **Module G — Policy Evolution Triage**: Evidence-based deterministic classification (`REGRESSION`, `INTENDED`, `UNCERTAIN`, `NO_RELAXATION`). Enforces the axiom that commit messages alone never prove intent.
- **Module H — Regression Timeline**: Chronological release DAG visualization with bisection localization to pinpoint regression introduction commits.
- **Module I — Security Findings**: Detailed finding workspace with canary leak evidence, state diffs, witness info, deterministic reproduction commands, and remediation advice.
- **Module J — Benchmark Lab**: Controlled benchmark generator running 7 categories against 7 comparison methods (AL-full, AL-no-SRE, AL-no-triage, B1-PoC, B2-diff, B3-static, B5-effectkind).
- **Module K — Experimental Results**: Displays canonical precision, recall, FPR, F1-score, 95% bootstrap confidence intervals, and headline sign-flip permutation tests ($p < 0.0001$).
- **Module L — Evidence Explorer**: Audit-grade raw request/response metadata viewer with secret masking and independent SQL mutation checking.
- **Module M — Report Generator**: Compiles project audit reports and benchmark evaluations in Markdown, CSV, and JSON formats.
- **Module N — Settings & Health**: System telemetry, database WAL status, sandbox no-egress boundaries, and operator audit trail.

---

## Quickstart & Localhost Execution

### Prerequisites
- Python 3.12+ (tested with Python 3.14 on Windows)
- Node.js 18+ and npm / pnpm

### 1. Install Backend Dependencies
```bash
python -m pip install -r requirements.txt
```

### 2. Run the Test Suite
To run the acceptance and validation tests:
```bash
python -m pytest tests/acceptance/phase17 tests/acceptance/phase16 -v
```

To run the complete platform regression suite across all phases:
```bash
python -m pytest tests/ -q
```
*Expected output: 438+ passed in ~2 minutes.*

For step-by-step installation instructions and Docker deployment, see [INSTALLATION.md](file:///c:/AUTHLINEAGE.APP/INSTALLATION.md).
For release history, see [CHANGELOG.md](file:///c:/AUTHLINEAGE.APP/CHANGELOG.md).
For open-source license information, see [LICENSE](file:///c:/AUTHLINEAGE.APP/LICENSE).
For citation instructions, see [CITATION.cff](file:///c:/AUTHLINEAGE.APP/CITATION.cff).

### 3. Start the Unified Server (Backend + Built Frontend)
```bash
python scripts/serve.py
```
Open **[http://127.0.0.1:5000](http://127.0.0.1:5000)** in your browser. The web interface and REST API are fully operational.

### 4. (Optional) Run Frontend in Vite Development Mode
```bash
cd frontend
npm run dev
```
Open **[http://localhost:5173](http://localhost:5173)** with hot-module reloading and automatic proxying to the Flask backend on port 5000.

---

## Controlled Benchmark Reproduction & Statistical Analysis

To deterministically re-run the 210-case controlled research experiment across all 7 methods:
```bash
python scripts/run_experiment.py -n 30 -s 20261121 -o experiments/results/controlled
```

To run the clustered statistical analysis and generate publication figures:
```bash
python scripts/analyse_clustered.py --input-dir experiments/results/controlled
```

To verify 100% byte-identical reproducibility:
```bash
python scripts/verify_reproducibility.py --input-dir experiments/results/controlled
```

### Real-World Application Integrations (Phase 9)

To run the complete real-world application integration suite across Flask, Django, MLflow, and Wagtail:
```bash
python scripts/run_integrations.py --app all
```

To execute an individual framework or application suite:
```bash
python scripts/run_integrations.py --app flask
python scripts/run_integrations.py --app django
python scripts/run_integrations.py --app mlflow
python scripts/run_integrations.py --app wagtail
```

To inspect Docker environment availability and image manifests:
```bash
python scripts/run_integrations.py --check-docker
```

### Canonical Benchmark Results Summary

| Method | Precision | Recall | FPR | F1-Score | 95% Bootstrap CI | FPR on INTENDED |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **AL-full** | **1.000** | **1.000** | **0.000** | **1.000** | **[1.000, 1.000]** | **0.0%** |
| AL-no-SRE | 1.000 | 0.500 | 0.000 | 0.667 | [0.667, 0.667] | 0.0% |
| AL-no-triage | 0.667 | 1.000 | 0.667 | 0.800 | [0.800, 0.800] | 100.0% |
| B1-PoC | 0.500 | 0.500 | 0.667 | 0.500 | [0.500, 0.500] | 100.0% |
| B2-diff | 0.667 | 1.000 | 0.667 | 0.800 | [0.800, 0.800] | 100.0% |
| B3-static | 0.500 | 0.500 | 0.667 | 0.500 | [0.500, 0.500] | 100.0% |
| B5-effectkind | 0.600 | 0.750 | 0.667 | 0.667 | [0.667, 0.667] | 100.0% |

- **Route-Mapping Accuracy (Regressions)**: 100.0%
- **Triage 4-Class Accuracy**: 100.0%
- **Headline Sign-Flip Permutation Test (AL-full vs B2-diff)**: $p = 9.999 \times 10^{-6} < 0.05$ (100,000 permutations)

---

## Security Guarantees & Host Boundaries

1. **No Public Probing**: The HTTP execution engine calls `assert_sandbox_host(url)` on every request. Public IP addresses and external domain names are categorically blocked.
2. **In-Process Default**: The primary evaluation engine executes in-process using Werkzeug test clients with full snapshot/restore cycles.
3. **Secret Redaction**: Passwords, bearer tokens, session identifiers, and canary strings are masked in the UI and exported logs.
4. **Audit Provenance**: Every project modification, analysis run, and benchmark execution is recorded to the persistent SQLite `audit_logs` table.

---

## Limitations and Future Work

- **Controlled Demonstration**: The 210 benchmark cases represent a controlled semi-synthetic dataset where labels are known by construction. Real-world accuracy across complex proprietary microservices requires natural human-annotated corpus validation.
- **Framework Adapters**: Full introspection support is currently validated for Flask (Werkzeug) and Django (URLconf). Adapters for FastAPI and Express are partially implemented.
- **Dynamic Authorization**: Context-dependent attribute-based access control (ABAC) policies with external identity providers (IdPs) are planned for future research releases.
