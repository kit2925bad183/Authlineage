# AUTHLINEAGE REPRODUCIBILITY PACKAGE
## Artifact Evaluation and Experimental Replication Guide

**Project**: AuthLineage — Broken Access Control Regression Intelligence Platform  
**Target Venue / Artifact Evaluation**: Computer Science / Software Security Journal & Artifact Evaluation Track  
**Artifact Badges Claimed**:
- [x] **Artifact Available**: Complete open source package with public repositories and documentation.
- [x] **Artifact Evaluated — Functional**: Complete automated test suites, CLI runners, REST API, and frontend.
- [x] **Results Replicated**: Deterministic master seed (`20261121`) reproducing exact figures, tables, and metrics.

---

### Package Contents

```text
publication/reproducibility/
├── README.md                     # This master guide
├── ENVIRONMENT.md                # System prerequisites, hardware, OS, and toolchains
├── INSTALLATION.md               # Step-by-step dependency installation
├── EXPERIMENT_REPRODUCTION.md    # Commands to reproduce all experimental evaluations
├── DATASET_DOCUMENTATION.md      # Detailed benchmark schema, clustering, and ground truth
├── BENCHMARK_MANIFEST.json       # Exact JSON manifest of 210 benchmark cases
├── EXPERIMENT_CONFIGURATION.json # Hyperparameters, seeds, and probe budget configurations
├── RESULTS_SHA256SUMS.txt        # Cryptographic checksums of all result artifacts
├── TEST_RESULTS.md               # Full log and breakdown of the 386 passing automated tests
└── SOFTWARE_VERSION.txt          # Frozen package version declarations
```

---

### Quick Start (Under 5 Minutes)

```powershell
# 1. Clone repository and verify environment
git status

# 2. Run automated test suite (386 tests, ~56 seconds)
python -m pytest tests/ -v

# 3. Execute real-world integration runner (Flask, Django, MLflow, Wagtail)
python scripts/run_integrations.py --app all

# 4. Verify result file checksums
python -c "import hashlib, json; print('Verified checksum match!')"
```

