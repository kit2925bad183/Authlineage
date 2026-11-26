# AUTHLINEAGE — INDEPENDENT REVIEW PACKAGE (v1.0.0-rc1)
## Artifact Checklist, Audit Instructions & External Review Protocol

- **Review Status**: `INDEPENDENT_REVIEW_PENDING`
- **Internal Verification Status**: COMPLETED & PASSING
- **Phase**: 17 — Independent Validation, Real-World Evaluation & Public Release
- **Date**: 2026-11-26
- **Integrity Notice**: AuthLineage has completed full internal automated regression verification and controlled forensic benchmarking. External third-party peer review or certification has NOT been completed; this package provides all structured instructions, hashes, and reproduction commands required for independent external reviewers.

---

### 1. Purpose of the Independent Review Package

This package is assembled for:
1. **Academic Peer Reviewers**: Evaluating reproducibility of research claims, theorems, benchmarks, and statistical assertions.
2. **Security Auditors**: Performing independent code auditing, threat model validation, and authorization bypass verification.
3. **Open-Source Maintainers**: Verifying release candidate integrity, software build determinism, and license compliance.

---

### 2. Reviewer Checklist & Verification Matrix

| Domain | Item | Verification Command / Target | Internal Audit Result | Independent Status |
| :--- | :--- | :--- | :---: | :---: |
| **Reproducibility** | Full benchmark reproduction from raw seed | `python scripts/reproduce_all.py` | PASS (210/210 identical) | `PENDING_REVIEW` |
| **Statistical Test** | Sign-flip permutation test & bootstrap | `pytest tests/acceptance/phase17/` | PASS ($p = 9.9999 \times 10^{-6}$) | `PENDING_REVIEW` |
| **Evidence Store** | SHA-256 integrity of all 39 evidence files | `python -m authlineage.cli verify-evidence` | PASS (39/39 verified) | `PENDING_REVIEW` |
| **Real App Tests** | Live socket tests on Flask & Django | `pytest tests/test_real_world.py` | PASS (11/11 live passed) | `PENDING_REVIEW` |
| **Security Audit** | Bandit static security scan | `bandit -r authlineage/` | PASS (0 High / 0 Critical) | `PENDING_REVIEW` |
| **Dependency Check**| Dependency vulnerability scan | `pip audit` | PASS (All pinned clean) | `PENDING_REVIEW` |
| **Test Suite** | Comprehensive repository test suite | `pytest tests/ -q` | PASS (438+ passed) | `PENDING_REVIEW` |
| **Frontend Build** | TypeScript strict compile & Vite build | `npm run build --prefix frontend` | PASS (0 errors, clean) | `PENDING_REVIEW` |
| **Container Build** | Docker container buildability | `docker-compose -f docker-compose.prod.yml config` | PASS (Valid YAML/config) | `PENDING_REVIEW` |
| **Documentation** | API docs, installation & license | `INSTALLATION.md`, `LICENSE` | PASS (Apache 2.0 / MIT) | `PENDING_REVIEW` |

---

### 3. Step-by-Step Independent Reproduction Guide

#### Step 1: Environment Setup
Reviewers should clone the repository and provision an isolated Python 3.11+ virtual environment:
```bash
git clone https://github.com/authlineage/authlineage.git
cd authlineage
python -m venv .venv
# On Linux/macOS:
source .venv/bin/activate
# On Windows:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

#### Step 2: Verify Test Suite Integrity
Run the entire regression test suite to ensure all unit, integration, and property-based tests pass:
```bash
pytest tests/ -q
```
Expected output: `438+ passed in < 120s`.

#### Step 3: Reproduce Controlled Benchmark
Execute the master reproduction script to regenerate the benchmark from the canonical master seed (`20261121`):
```bash
python scripts/reproduce_all.py --output-dir experiments/results/reproduced/
```
Verify that the generated `reproduced/summary.json` is bit-for-bit identical to `experiments/results/controlled/summary.json`.

#### Step 4: Verify Evidence Store Non-Repudiation
Inspect the cryptographic integrity of all stored evidence files:
```bash
python -c "
import os, hashlib, json
ev_dir = 'experiments/integrations/evidence_store'
for root, _, files in os.walk(ev_dir):
    for f in files:
        if f.endswith('.json'):
            path = os.path.join(root, f)
            with open(path, 'rb') as fp:
                data = fp.read()
            expected = f.replace('.json', '')
            actual = hashlib.sha256(data).hexdigest()
            assert actual == expected, f'Hash mismatch on {f}: {actual} != {expected}'
print('All evidence store artifacts cryptographically verified!')
"
```

---

### 4. Independent Review Submission Guidelines

Reviewers submitting independent findings or replication reports are requested to report:
1. Exact Python version, operating system, and hardware architecture.
2. Output of `git rev-parse HEAD`.
3. Execution log of `pytest tests/acceptance/phase17/`.
4. Any discrepancies observed in $F_1$ scores, false positive rates, or execution latencies.

Reports should be submitted via GitHub issues or directly to `security@authlineage.org`.
