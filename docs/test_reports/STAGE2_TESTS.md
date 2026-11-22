Executed: 40 tests; failed: 0. Source: `docs/test_reports/stage2_junit.xml` (pytest JUnit XML).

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
| `tests.acceptance.test_stage2::test_m1_two_apps_three_releases_equivalent_built_and_started` | PASS | — | `python -m pytest tests/acceptance/test_stage2.py::test_m1_two_apps_three_releases_equivalent_built_and_started` |
| `tests.acceptance.test_stage2::test_tag_role_classification_consistent` | PASS | — | `python -m pytest tests/acceptance/test_stage2.py::test_tag_role_classification_consistent` |
| `tests.acceptance.test_stage2::test_m9_routes_extracted_and_expected_route_present` | PASS | — | `python -m pytest tests/acceptance/test_stage2.py::test_m9_routes_extracted_and_expected_route_present` |
| `tests.acceptance.test_stage2::test_m9_principals_created_and_logged_in` | PASS | — | `python -m pytest tests/acceptance/test_stage2.py::test_m9_principals_created_and_logged_in` |
| `tests.acceptance.test_stage2::test_m1_snapshot_restore_measured` | PASS | — | `python -m pytest tests/acceptance/test_stage2.py::test_m1_snapshot_restore_measured` |
| `tests.unit.test_adapters_routes::test_flask_fixture_100pct_recall` | PASS | — | `python -m pytest tests/unit/test_adapters_routes.py::test_flask_fixture_100pct_recall` |
| `tests.unit.test_adapters_routes::test_flask_fixture_normalises_converters` | PASS | — | `python -m pytest tests/unit/test_adapters_routes.py::test_flask_fixture_normalises_converters` |
| `tests.unit.test_adapters_routes::test_werkzeug_map_drops_auto_methods` | PASS | — | `python -m pytest tests/unit/test_adapters_routes.py::test_werkzeug_map_drops_auto_methods` |
| `tests.unit.test_adapters_routes::test_django_pattern_normalisation[^admin/pages/(?P<page_id>\\d+)/edit/$-/admin/pages/{page_id}/edit/]` | PASS | — | `python -m pytest tests/unit/test_adapters_routes.py::test_django_pattern_normalisation[^admin/pages/(?P<page_id>\\d+)/edit/$-/admin/pages/{page_id}/edit/]` |
| `tests.unit.test_adapters_routes::test_django_pattern_normalisation[^api/v2/documents/$-/api/v2/documents/]` | PASS | — | `python -m pytest tests/unit/test_adapters_routes.py::test_django_pattern_normalisation[^api/v2/documents/$-/api/v2/documents/]` |
| `tests.unit.test_adapters_routes::test_django_pattern_normalisation[^sitemap\\.xml$-/sitemap.xml]` | PASS | — | `python -m pytest tests/unit/test_adapters_routes.py::test_django_pattern_normalisation[^sitemap\\.xml$-/sitemap.xml]` |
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
| `tests.unit.test_models_and_manager::test_route_key` | PASS | — | `python -m pytest tests/unit/test_models_and_manager.py::test_route_key` |
| `tests.unit.test_models_and_manager::test_provenance_has_timestamp` | PASS | — | `python -m pytest tests/unit/test_models_and_manager.py::test_provenance_has_timestamp` |
| `tests.unit.test_models_and_manager::test_sha256_json_stable_and_order_independent` | PASS | — | `python -m pytest tests/unit/test_models_and_manager.py::test_sha256_json_stable_and_order_independent` |
| `tests.unit.test_models_and_manager::test_principal_defaults` | PASS | — | `python -m pytest tests/unit/test_models_and_manager.py::test_principal_defaults` |
| `tests.unit.test_models_and_manager::test_tag_contains_commit_uses_git` | PASS | — | `python -m pytest tests/unit/test_models_and_manager.py::test_tag_contains_commit_uses_git` |
| `tests.unit.test_models_and_manager::test_classify_release` | PASS | — | `python -m pytest tests/unit/test_models_and_manager.py::test_classify_release` |
