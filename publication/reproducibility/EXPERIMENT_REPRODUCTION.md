# AUTHLINEAGE — EXPERIMENT REPRODUCTION GUIDE

### 1. Reproducing Controlled Benchmark Evaluation

To execute the 210 benchmark evaluations across all 7 evaluation methods:

```bash
# Run the complete experimental evaluation suite
python -m pytest tests/acceptance/phase8/ -v
python -m pytest tests/unit/test_phase8_analysis.py -v
```

This reproduces:
1. `experiments/results/controlled/summary.json`
2. `experiments/results/controlled/per_case.json`
3. `experiments/results/controlled/metrics_by_method.csv`
4. `experiments/results/controlled/route_mapping_metrics.csv`
5. `experiments/results/controlled/triage_metrics.csv`
6. `experiments/results/controlled/intended_change_fpr.csv`
7. `experiments/results/controlled/statistical_tests.json`

### 2. Reproducing Real-World Application Integrations

```bash
# Run real Flask, Django, MLflow, and Wagtail integrations
python scripts/run_integrations.py --app all
```

Outputs will be generated in `experiments/integrations/` with immutable records in `experiments/integrations/evidence_store/`.

### 3. Reproducing Publication Figures and Tables

```bash
# Generate high-resolution figures and CSV tables
python scripts/generate_publication_assets.py
```
All assets will be updated in `publication/figures/` and `publication/tables/`.

