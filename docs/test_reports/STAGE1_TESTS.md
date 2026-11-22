Executed: 23 tests; failed: 0. Source: `docs/test_reports/stage1_junit.xml` (pytest JUnit XML).

Expected result for every test = PASS (assertions are in the test code).

| Test | Actual | Error details | Reproduce |
|---|---|---|---|
| `tests.acceptance.test_stage1_clustered_reanalysis::test_refuses_wrong_hash` | PASS | — | `python -m pytest tests/acceptance/test_stage1_clustered_reanalysis.py::test_refuses_wrong_hash` |
| `tests.acceptance.test_stage1_clustered_reanalysis::test_refuses_missing_input` | PASS | — | `python -m pytest tests/acceptance/test_stage1_clustered_reanalysis.py::test_refuses_missing_input` |
| `tests.acceptance.test_stage1_clustered_reanalysis::test_refuses_output_into_original_folder` | PASS | — | `python -m pytest tests/acceptance/test_stage1_clustered_reanalysis.py::test_refuses_output_into_original_folder` |
| `tests.acceptance.test_stage1_clustered_reanalysis::test_small_run_keeps_originals_and_reproduces_original_mcnemar` | PASS | — | `python -m pytest tests/acceptance/test_stage1_clustered_reanalysis.py::test_small_run_keeps_originals_and_reproduces_original_mcnemar` |
| `tests.acceptance.test_stage1_integrity::test_pilot_originals_unchanged` | PASS | — | `python -m pytest tests/acceptance/test_stage1_integrity.py::test_pilot_originals_unchanged` |
| `tests.acceptance.test_stage1_integrity::test_dataset_provenance_document_sections` | PASS | — | `python -m pytest tests/acceptance/test_stage1_integrity.py::test_dataset_provenance_document_sections` |
| `tests.acceptance.test_stage1_integrity::test_upstream_licence_table_complete` | PASS | — | `python -m pytest tests/acceptance/test_stage1_integrity.py::test_upstream_licence_table_complete` |
| `tests.acceptance.test_stage1_integrity::test_seed_files_not_committed_outside_cache` | PASS | — | `python -m pytest tests/acceptance/test_stage1_integrity.py::test_seed_files_not_committed_outside_cache` |
| `tests.acceptance.test_stage1_integrity::test_docker_feasibility_records_have_required_fields` | PASS | — | `python -m pytest tests/acceptance/test_stage1_integrity.py::test_docker_feasibility_records_have_required_fields` |
| `tests.acceptance.test_stage1_integrity::test_gate_g2_two_apps_three_or_more_started_releases_with_egress_blocked` | PASS | — | `python -m pytest tests/acceptance/test_stage1_integrity.py::test_gate_g2_two_apps_three_or_more_started_releases_with_egress_blocked` |
| `tests.unit.test_analyse_clustered::test_holm_matches_hand_computation` | PASS | — | `python -m pytest tests/unit/test_analyse_clustered.py::test_holm_matches_hand_computation` |
| `tests.unit.test_analyse_clustered::test_holm_caps_at_one` | PASS | — | `python -m pytest tests/unit/test_analyse_clustered.py::test_holm_caps_at_one` |
| `tests.unit.test_analyse_clustered::test_sign_flip_exact_all_positive` | PASS | — | `python -m pytest tests/unit/test_analyse_clustered.py::test_sign_flip_exact_all_positive` |
| `tests.unit.test_analyse_clustered::test_sign_flip_exact_balanced_is_large` | PASS | — | `python -m pytest tests/unit/test_analyse_clustered.py::test_sign_flip_exact_balanced_is_large` |
| `tests.unit.test_analyse_clustered::test_sign_flip_degenerate` | PASS | — | `python -m pytest tests/unit/test_analyse_clustered.py::test_sign_flip_degenerate` |
| `tests.unit.test_analyse_clustered::test_sign_flip_monte_carlo_floor` | PASS | — | `python -m pytest tests/unit/test_analyse_clustered.py::test_sign_flip_monte_carlo_floor` |
| `tests.unit.test_analyse_clustered::test_bootstrap_deterministic_with_seed` | PASS | — | `python -m pytest tests/unit/test_analyse_clustered.py::test_bootstrap_deterministic_with_seed` |
| `tests.unit.test_analyse_clustered::test_bootstrap_resamples_whole_clusters` | PASS | — | `python -m pytest tests/unit/test_analyse_clustered.py::test_bootstrap_resamples_whole_clusters` |
| `tests.unit.test_analyse_clustered::test_rates` | PASS | — | `python -m pytest tests/unit/test_analyse_clustered.py::test_rates` |
| `tests.unit.test_kappa::test_perfect_agreement` | PASS | — | `python -m pytest tests/unit/test_kappa.py::test_perfect_agreement` |
| `tests.unit.test_kappa::test_textbook_example` | PASS | — | `python -m pytest tests/unit/test_kappa.py::test_textbook_example` |
| `tests.unit.test_kappa::test_degenerate_cases` | PASS | — | `python -m pytest tests/unit/test_kappa.py::test_degenerate_cases` |
| `tests.unit.test_kappa::test_length_mismatch` | PASS | — | `python -m pytest tests/unit/test_kappa.py::test_length_mismatch` |
