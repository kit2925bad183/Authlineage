"""Controlled benchmark framework and evaluation baselines for AuthLineage (Phase 7 §4–§6)."""
from __future__ import annotations

from authlineage.benchmark.case_models import (
    BENCHMARK_CATEGORIES,
    BenchmarkCase,
    BenchmarkManifest,
    MethodResult,
)
from authlineage.benchmark.cases import (
    CATEGORIES,
    Case,
    generate,
)
from authlineage.benchmark.fixtures import (
    make_benchmark_target,
    setup_benchmark_context,
)
from authlineage.benchmark.generators import (
    derive_instance_seed,
    generate_benchmark_cases,
)
from authlineage.benchmark.ground_truth import get_ground_truth
from authlineage.benchmark.manifest import (
    DEFAULT_MANIFEST_PATH,
    build_manifest,
    load_manifest,
    save_manifest,
)
from authlineage.benchmark.methods import (
    ATTACK,
    LEGIT,
    OP,
    setup,
    MAX_PROBE_BUDGET,
    METHODS,
    Prediction,
    ProbeCounter,
    method_b1_poc,
    method_b2_diff,
    method_b3_static,
    method_b5_effectkind,
    method_full,
    method_no_sre,
    method_no_triage,
    run_evaluation_method,
    _relaxed_on,
)
from authlineage.benchmark.metrics import (
    BinaryClassificationMetrics,
    IntendedChangeFPR,
    RouteMappingMetrics,
    TriageMetrics,
    compute_binary_metrics,
    compute_fpr_on_intended,
    compute_route_mapping_metrics,
    compute_triage_metrics,
    normalize_route_template,
    normalize_triage_label,
)
from authlineage.benchmark.validation import (
    BenchmarkValidationError,
    validate_benchmark_suite,
)

__all__ = [
    "BENCHMARK_CATEGORIES",
    "BenchmarkCase",
    "BenchmarkManifest",
    "MethodResult",
    "Case",
    "CATEGORIES",
    "generate",
    "generate_benchmark_cases",
    "derive_instance_seed",
    "get_ground_truth",
    "build_manifest",
    "save_manifest",
    "load_manifest",
    "DEFAULT_MANIFEST_PATH",
    "validate_benchmark_suite",
    "BenchmarkValidationError",
    "setup_benchmark_context",
    "make_benchmark_target",
    "METHODS",
    "run_evaluation_method",
    "Prediction",
    "ProbeCounter",
    "MAX_PROBE_BUDGET",
    "method_full",
    "method_no_sre",
    "method_no_triage",
    "method_b1_poc",
    "method_b2_diff",
    "method_b3_static",
    "method_b5_effectkind",
]
