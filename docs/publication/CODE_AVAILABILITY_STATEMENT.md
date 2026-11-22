# Code availability statement

All source code, framework adapters, the effect oracle, semantic route equivalence and triage
implementations, the benchmark generator, the experiment runner and the statistical analysis scripts are
released in the AuthLineage repository with a dependency lock file (`requirements.lock`) and Docker
recipes. All reported controlled results regenerate deterministically via `scripts/run_experiment.py`
(seed 20261121); the pilot re-analysis via `scripts/analyse_clustered.py`.
