"""Benchmark fixtures and context setup helpers (Phase 7 §4)."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from authlineage.adapters.base import routes_from_werkzeug_map
from authlineage.benchmark.appgen import ReleaseSpec, make_app, seed_store
from authlineage.benchmark.case_models import BenchmarkCase
from authlineage.benchmark.cases import Case
from authlineage.execution.executor import InProcessTarget
from authlineage.witness.witness import AuthzClass, OpDescriptor, build_witness

ATTACK_CLASSES = [
    AuthzClass("other-tenant", "t1-owner", None),
    AuthzClass("same-tenant-other", "t0-other", None),
]
LEGIT_CLASS = AuthzClass("owner", "t0-owner", None)
DEFAULT_OP = OpDescriptor(kind="read", resource_type="doc", transition_class="none")


def make_benchmark_target(spec: ReleaseSpec, canary: str, target_id: str) -> Tuple[Any, InProcessTarget]:
    """Instantiates a target store and InProcessTarget for a release specification."""
    store = seed_store()
    if target_id in store.docs:
        store.docs[target_id]["secret"] = canary
    app = make_app(spec, store)
    return store, InProcessTarget(app, store)


def setup_benchmark_context(case: Case | BenchmarkCase) -> Dict[str, Any]:
    """Prepares execution context, witness, targets, and routes for a benchmark case."""
    seed = case.seed if hasattr(case, "seed") else case.instance_seed
    canary = "cnry_" + f"{seed:04d}" + "aa" * 14
    tid = case.target_id

    sv, tv = make_benchmark_target(case.vuln_spec, canary, tid)
    sf, tf = make_benchmark_target(case.fixed_spec, canary, tid)
    sl, tl = make_benchmark_target(case.later_spec, canary, tid)

    attack = [AuthzClass(a.label, a.principal_uid, tid) for a in ATTACK_CLASSES]
    legit = AuthzClass(LEGIT_CLASS.label, LEGIT_CLASS.principal_uid, tid)

    witness = build_witness(tv, tf, "GET", "/api/docs/{id}", DEFAULT_OP, legit, attack, canary, tid)
    later_app = make_app(case.later_spec, sl)

    routes = [
        (r.method, r.path_template)
        for r in routes_from_werkzeug_map(later_app.url_map.iter_rules())
        if "/api/" in r.path_template and r.method in ("GET", "POST", "PUT", "DELETE")
    ]

    return {
        "canary": canary,
        "tid": tid,
        "witness": witness,
        "later_target": tl,
        "later_store": sl,
        "routes": routes,
    }

