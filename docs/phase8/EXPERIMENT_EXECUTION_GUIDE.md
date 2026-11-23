# Phase 8: Experiment Execution Guide & Reproduction Workflow

This guide details the exact, verified commands required to execute, analyze, and inspect the AuthLineage experimental evaluation.

---

## 1. Quickstart: Full End-to-End Workflow

```bash
# 1. Run all automated tests (351 tests across all phases)
python -m pytest tests/ -q

# 2. Run the 210-case controlled experiment across all 7 methods
python scripts/run_experiment.py -n 30 -s 20261121 -o experiments/results/controlled

# 3. Perform clustered statistical analysis and generate publication figures
python scripts/analyse_clustered.py --input-dir experiments/results/controlled

# 4. Verify 100% byte-identical reproducibility of output JSON
python scripts/verify_reproducibility.py --input-dir experiments/results/controlled

# 5. Launch the local web application and dashboard
python scripts/serve.py
```

---

## 2. Experiment Runner Options (`scripts/run_experiment.py`)

The experiment runner supports flexible configuration options:

```bash
python scripts/run_experiment.py [OPTIONS]
```

### Options:
- `-n, --instances INTEGER`: Number of application instances per category (default: `30`, producing \( 30 \times 7 = 210 \) cases).
- `-s, --seed INTEGER`: Master integer random seed (default: `20261121`).
- `-o, --output-dir PATH`: Directory where result files are stored (default: `experiments/results/controlled`).
- `-b, --budget INTEGER`: Maximum probe requests allocated per case (default: `50`).
- `-B, --bootstrap-resamples INTEGER`: Number of cluster bootstrap iterations (default: `10,000`).
- `-P, --permutation-resamples INTEGER`: Number of sign-flip permutation iterations (default: `100,000`).
- `--validate-only`: Validates benchmark case generation without running methods.
- `--reproducible`: Enforces reproducibility checks during execution.

### Fast Development Run (Quick Smoke Test):
To run a fast development test with 3 instances per category (21 total cases):
```bash
python scripts/run_experiment.py -n 3 -s 20261121
```

---

## 3. Clustered Analysis Options (`scripts/analyse_clustered.py`)

```bash
# Phase 8 Controlled Analysis (reads per_case.json and generates publication figures)
python scripts/analyse_clustered.py --input-dir experiments/results/controlled

# Phase 4/5 Pilot Clustered Reanalysis Mode
python scripts/analyse_clustered.py --input exp/test_results.csv --out exp/results/clustered --B 10000 --n-perm 100000
```

---

## 4. Generated Artifact Directory Structure

Upon completion, `experiments/results/controlled/` contains:
```text
experiments/results/controlled/
├── figures/
│   ├── detection_performance.png   # Precision, Recall, F1 with 95% CIs
│   ├── intended_change_fpr.png     # FPR on INTENDED changes (safety metric)
│   └── confusion_matrix_full.png   # 4-class triage confusion matrix
├── intended_change_fpr.csv         # Table of false alarm rates on intended changes
├── metrics_by_method.csv           # Complete binary metrics for all 7 methods
├── per_case.json                   # Detailed audit record for every case & method
├── reproducibility_manifest.json   # Environment, commit, and SHA-256 hashes
├── route_mapping_metrics.csv       # Route mapping accuracy and coverage
├── statistical_tests.json          # Bootstrap CIs, sign-flip test, hypothesis results
├── summary.json                    # Consolidated experiment summary
└── triage_metrics.csv              # 4-class triage accuracy and macro F1
```

---

## 5. Web Interface Access

Start the unified server:
```bash
python scripts/serve.py
```
Open **[http://127.0.0.1:5000](http://127.0.0.1:5000)** in your browser and navigate to:
- **Benchmark Lab**: Real-time suite execution and ground-truth manifest inspector.
- **Research Evaluation**: Publication figures, statistical analysis, H1–H5 hypothesis validation, and individual Case Explorer.
- **Evidence Explorer**: Content-addressed storage (CAS) cryptographic integrity verification.

