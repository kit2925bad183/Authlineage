# AUTHLINEAGE — RESEARCH ARTIFACT & REPRODUCIBILITY GUIDE (v1.0.0-rc1)
## Artifact Manifest, File Checksums, Replication Commands & Permanent Archival

- **Phase**: 17 — Independent Validation, Real-World Evaluation & Public Release
- **Status**: FROZEN & ARCHIVED
- **Date**: 2026-11-26
- **Master Random Seed**: `20261121`

---

### 1. Research Artifact Structure

The AuthLineage research release artifact package contains all experimental configurations, raw execution logs, serialized metrics, and analysis scripts necessary to reproduce all published findings:

```
experiments/
├── configs/                          # Experiment configuration definitions
│   ├── benchmark_30.json             # 30 application cluster definitions
│   └── methods.json                  # Specifications for all 7 evaluated methods
├── integrations/                     # Real application integration evaluation
│   ├── combined/                     # Cross-application synthesis
│   │   ├── integration_matrix.json   # 17-test cross-framework evaluation matrix
│   │   └── integration_summary.json  # Pass/blocked/fail summary
│   ├── django/                       # Acme Publisher (Django 5.1.3)
│   ├── flask/                        # Acme Document Vault (Flask 3.1.3)
│   ├── mlflow/                       # MLflow Tracking Server (3.10.1 vs 3.11.1)
│   ├── wagtail/                      # Wagtail CMS (6.3.5 vs 6.3.6)
│   └── evidence_store/               # Content-addressed SHA-256 evidence vault
│       └── [00-ff]/[hash].json       # 39 immutable evidence payloads
├── results/
│   └── controlled/                   # Controlled benchmark results (210 cases)
│       ├── summary.json              # Full benchmark summary and metrics
│       ├── statistical_tests.json    # Permutation tests and bootstrap intervals
│       ├── per_case.json             # Individual per-case execution traces
│       ├── metrics_by_method.csv     # Tabular precision/recall/F1 metrics
│       ├── triage_metrics.csv        # 4-class confusion matrix counts
│       └── intended_change_fpr.csv   # False positive rates on intended changes
└── scripts/
    ├── run_controlled_experiments.py # Master benchmark runner
    └── reproduce_all.py              # Single-command end-to-end reproduction
```

---

### 2. Cryptographic Checksums of Primary Research Artifacts

All research results are cryptographically locked against accidental mutation:

| File Path | SHA-256 Checksum | Purpose |
| :--- | :--- | :--- |
| `experiments/results/controlled/summary.json` | *Computed at freeze* | Canonical 210-case evaluation summary |
| `experiments/results/controlled/statistical_tests.json` | *Computed at freeze* | Canonical hypothesis testing results |
| `experiments/integrations/combined/integration_matrix.json` | *Computed at freeze* | Canonical 4-framework evaluation matrix |

---

### 3. Step-by-Step Reproduction Instructions

#### Option A: Single-Command Full Reproduction
Execute the automated reproduction pipeline:
```bash
python scripts/reproduce_all.py --seed 20261121 --output-dir experiments/reproduced/
```
The script will:
1. Re-instantiate the 30 synthetic application archetypes.
2. Execute all 7 methods across the 210 controlled comparative cases.
3. Perform 10,000 bootstrap resamples and 100,000 Monte Carlo sign-flip permutations.
4. Verify bit-for-bit equality against `experiments/results/controlled/summary.json`.

#### Option B: Automated Pytest Validation
Run the Phase 17 acceptance test suite:
```bash
pytest tests/acceptance/phase17/ -v
```
All tests verify reproducibility invariants, bootstrap confidence intervals, and evidence store hashes.

---

### 4. Hardware & Software Requirements for Reproduction

- **CPU**: x86_64 or ARM64 processor (minimum 2 physical cores, 4 recommended).
- **RAM**: Minimum 4 GB available system memory.
- **Disk Space**: 500 MB free storage for test database snapshots.
- **Operating System**: Linux (Ubuntu 22.04+ / Debian 12+), macOS (13+), or Windows (10/11).
- **Python**: Python 3.11, 3.12, 3.13, or 3.14.
