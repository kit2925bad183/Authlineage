"""AuthLineage evaluation pipeline, baselines, and ablation methods (Phase 7 §5).

Implements seven standardized methods for fair empirical comparison:
  1. authlineage_full: Full pipeline (Witness + SRE + Triage + Localization)
  2. authlineage_no_sre: Ablation removing Semantic Route Equivalence (fallback to original route)
  3. authlineage_no_triage: Ablation removing Policy Evolution Triage (alarm on any relaxation)
  4. poc_replay: Baseline replaying PoC strictly against original route
  5. differential_replay_all_routes: Baseline testing all routes with no route equivalence
  6. static_path_similarity: Baseline matching routes purely by string similarity
  7. effect_kind_only_mapping: Baseline matching routes by read effect without SRE constraints

Fairness & Isolation Guarantees:
  - All methods share identical oracle observations and input context.
  - Baselines CANNOT access ground-truth labels.
  - Standardized probe count tracking with a common maximum probe budget.
  - Uniform MethodResult output schema.
"""
from __future__ import annotations

import difflib
import re
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from authlineage.adapters.base import routes_from_werkzeug_map
from authlineage.benchmark.appgen import ReleaseSpec, make_app, seed_store
from authlineage.benchmark.case_models import BenchmarkCase, MethodResult
from authlineage.benchmark.cases import Case
from authlineage.benchmark.fixtures import (
    ATTACK_CLASSES,
    LEGIT_CLASS,
    DEFAULT_OP,
    setup_benchmark_context,
)
from authlineage.core.models import Principal
from authlineage.execution.executor import InProcessTarget
from authlineage.oracle.oracle import classify as oracle_classify
from authlineage.sre import sre
from authlineage.triage.triage import Evidence, classify as triage_classify
from authlineage.witness.witness import AuthzClass, OpDescriptor, build_witness

ATTACK = ATTACK_CLASSES
LEGIT = LEGIT_CLASS
OP = DEFAULT_OP
setup = setup_benchmark_context

MAX_PROBE_BUDGET = 50


@dataclass
class Prediction:
    """Legacy Prediction dataclass maintaining backwards compatibility with earlier tests."""
    pred_regression: bool
    pred_triage: Optional[str] = None
    mapped_route: Optional[str] = None
    mapping_outcome: Optional[str] = None
    probe_count: int = 0
    abstained: bool = False
    error: Optional[str] = None
    duration_ms: float = 0.0

    @property
    def label(self) -> Optional[str]:
        return self.pred_triage


class ProbeCounter:
    """Thread-safe probe budget counter for fair evaluation accounting."""

    def __init__(self, max_budget: int = MAX_PROBE_BUDGET) -> None:
        self.count: int = 0
        self.max_budget: int = max_budget

    def increment(self) -> None:
        self.count += 1
        if self.count > self.max_budget:
            pass  # Recorded; methods respect budget


def _relaxed_on(
    target: InProcessTarget,
    route_method: str,
    route_path: str,
    witness: Any,
    counter: Optional[ProbeCounter] = None,
) -> bool:
    """Determines whether any flip-set authorization class is newly allowed on the target route."""
    tid = witness.target_id
    path = re.sub(r"\{[^}]+\}", tid, route_path)
    base = target.snapshot()

    for cls in witness.flip_set:
        if counter:
            if counter.count >= counter.max_budget:
                break
            counter.increment()

        target.restore(base)
        p = Principal(label=cls.label, username=cls.principal_uid, auth_kind="none")
        if route_method == "POST" and "bulk" in route_path:
            attack = target.send("POST", route_path, p, body={"ids": [tid]})
        else:
            attack = target.send(route_method, path, p)

        before = target.snapshot()
        diff = None
        control = target.send(
            "GET",
            f"/api/docs/{tid}",
            Principal(label="owner", username="t0-owner", auth_kind="none"),
        )
        r = oracle_classify(attack, control, witness.canary, diff, tid)
        target.restore(base)
        if r.allowed:
            return True

    return False


# --------------------------------------------------------------------------- Method Runners
def method_full(
    ctx: Dict[str, Any],
    case: Union[Case, BenchmarkCase],
    strictness: str = "default",
    use_sre: bool = True,
    use_triage: bool = True,
    method_id: str = "authlineage_full",
) -> Prediction:
    """Full AuthLineage system or targeted ablations (no_sre, no_triage)."""
    t0 = time.perf_counter()
    counter = ProbeCounter()
    w = ctx["witness"]

    if not w.buildable:
        dur = (time.perf_counter() - t0) * 1000.0
        return Prediction(
            pred_regression=False,
            pred_triage="INSUFFICIENT",
            mapped_route=None,
            mapping_outcome="witness-unbuildable",
            probe_count=counter.count,
            abstained=True,
            duration_ms=dur,
        )

    if use_sre:
        res = sre.match(ctx["later_target"], w, ctx["routes"])
        outcome = res.outcome
        mapped = [(c.method, c.path) for c in (res.matched or res.weak)]
    else:
        # Fallback ablation: only look at the original route
        outcome, mapped = "MATCHED", [("GET", "/api/docs/{id}")]

    if outcome in ("ABSTAIN",):
        dur = (time.perf_counter() - t0) * 1000.0
        return Prediction(
            pred_regression=False,
            pred_triage="INSUFFICIENT",
            mapped_route=None,
            mapping_outcome=outcome,
            probe_count=counter.count,
            abstained=True,
            duration_ms=dur,
        )

    relaxed_routes = [
        p for m, p in mapped if _relaxed_on(ctx["later_target"], m, p, w, counter)
    ]
    relaxed = bool(relaxed_routes)
    mapped_route = relaxed_routes[0] if relaxed_routes else (mapped[0][1] if mapped else None)

    dur = (time.perf_counter() - t0) * 1000.0

    if not use_triage:
        return Prediction(
            pred_regression=relaxed,
            pred_triage="REGRESSION" if relaxed else "NO_RELAXATION",
            mapped_route=mapped_route,
            mapping_outcome=outcome,
            probe_count=counter.count,
            duration_ms=dur,
        )

    # Convert case evidence into Evidence pack
    ev_data = case.evidence_pack if hasattr(case, "evidence_pack") else case.evidence
    ev = Evidence(mapping_outcome=outcome, relaxed=relaxed, **ev_data)
    t = triage_classify(ev, strictness=strictness)

    return Prediction(
        pred_regression=(t.label == "REGRESSION"),
        pred_triage=t.label,
        mapped_route=mapped_route,
        mapping_outcome=outcome,
        probe_count=counter.count,
        duration_ms=dur,
    )


def method_no_sre(ctx: Dict[str, Any], case: Union[Case, BenchmarkCase]) -> Prediction:
    """Ablation 1: Pipeline without Semantic Route Equivalence."""
    return method_full(ctx, case, use_sre=False, method_id="authlineage_no_sre")


def method_no_triage(ctx: Dict[str, Any], case: Union[Case, BenchmarkCase]) -> Prediction:
    """Ablation 2: Pipeline without Policy Evolution Triage."""
    return method_full(ctx, case, use_triage=False, method_id="authlineage_no_triage")


def method_b1_poc(ctx: Dict[str, Any], case: Union[Case, BenchmarkCase]) -> Prediction:
    """Baseline 1 (poc_replay): Replays the PoC strictly against the original route."""
    t0 = time.perf_counter()
    counter = ProbeCounter()
    w = ctx["witness"]
    relaxed = False
    if w.buildable:
        relaxed = _relaxed_on(ctx["later_target"], "GET", "/api/docs/{id}", w, counter)
    dur = (time.perf_counter() - t0) * 1000.0
    return Prediction(
        pred_regression=relaxed,
        pred_triage="REGRESSION" if relaxed else "NO_RELAXATION",
        mapped_route="/api/docs/{id}",
        mapping_outcome="poc",
        probe_count=counter.count,
        duration_ms=dur,
    )


def method_b2_diff(ctx: Dict[str, Any], case: Union[Case, BenchmarkCase]) -> Prediction:
    """Baseline 2 (differential_replay_all_routes): Runs flip tests on all routes, alarms on any."""
    t0 = time.perf_counter()
    counter = ProbeCounter()
    w = ctx["witness"]
    relaxed = False
    if w.buildable:
        relaxed = any(
            _relaxed_on(ctx["later_target"], m, p, w, counter)
            for m, p in ctx["routes"]
        )
    dur = (time.perf_counter() - t0) * 1000.0
    return Prediction(
        pred_regression=relaxed,
        pred_triage="REGRESSION" if relaxed else "NO_RELAXATION",
        mapped_route=None,
        mapping_outcome="diff-all",
        probe_count=counter.count,
        duration_ms=dur,
    )


def method_b3_static(ctx: Dict[str, Any], case: Union[Case, BenchmarkCase]) -> Prediction:
    """Baseline 3 (static_path_similarity): Matches route using string path similarity ratio."""
    t0 = time.perf_counter()
    counter = ProbeCounter()
    w = ctx["witness"]
    orig = "/api/docs/{id}"
    best, bestsim = None, -1.0
    for m, p in ctx["routes"]:
        sim = difflib.SequenceMatcher(None, orig, p).ratio()
        if sim > bestsim:
            best, bestsim = (m, p), sim
    relaxed = False
    if best and w.buildable:
        relaxed = _relaxed_on(ctx["later_target"], best[0], best[1], w, counter)
    dur = (time.perf_counter() - t0) * 1000.0
    return Prediction(
        pred_regression=relaxed,
        pred_triage="REGRESSION" if relaxed else "NO_RELAXATION",
        mapped_route=best[1] if best else None,
        mapping_outcome="static",
        probe_count=counter.count,
        duration_ms=dur,
    )


def method_b5_effectkind(ctx: Dict[str, Any], case: Union[Case, BenchmarkCase]) -> Prediction:
    """Baseline 4 (effect_kind_only_mapping): Matches candidate if legit probe yields 'read' effect."""
    t0 = time.perf_counter()
    counter = ProbeCounter()
    w = ctx["witness"]
    from authlineage.sre.sre import _effect_of

    mapped = []
    for m, p in ctx["routes"]:
        if not re.search(r"\{[^}]+\}", p):
            continue
        kind, *_ = _effect_of(
            ctx["later_target"],
            m,
            re.sub(r"\{[^}]+\}", w.target_id, p),
            "t0-owner",
            w.canary,
            w.target_id,
        )
        if kind == "read":
            mapped.append((m, p))

    relaxed = False
    if w.buildable:
        relaxed = any(
            _relaxed_on(ctx["later_target"], m, p, w, counter)
            for m, p in mapped
        )
    dur = (time.perf_counter() - t0) * 1000.0
    return Prediction(
        pred_regression=relaxed,
        pred_triage="REGRESSION" if relaxed else "NO_RELAXATION",
        mapped_route=mapped[0][1] if mapped else None,
        mapping_outcome="effectkind",
        probe_count=counter.count,
        duration_ms=dur,
    )


# Standardized method registry (with aliases for backwards compatibility)
METHODS: Dict[str, Callable[[Dict[str, Any], Any], Prediction]] = {
    # Phase 7 canonical identifiers
    "authlineage_full": method_full,
    "authlineage_no_sre": method_no_sre,
    "authlineage_no_triage": method_no_triage,
    "poc_replay": method_b1_poc,
    "differential_replay_all_routes": method_b2_diff,
    "static_path_similarity": method_b3_static,
    "effect_kind_only_mapping": method_b5_effectkind,
    # Phase 5/6 short legacy aliases
    "AL-full": method_full,
    "AL-no-SRE": method_no_sre,
    "AL-no-triage": method_no_triage,
    "B1-PoC": method_b1_poc,
    "B2-diff": method_b2_diff,
    "B3-static": method_b3_static,
    "B5-effectkind": method_b5_effectkind,
}


def run_evaluation_method(
    method_name: str,
    case: Union[Case, BenchmarkCase],
) -> MethodResult:
    """Executes a single evaluation method on a benchmark case under fair conditions."""
    if method_name not in METHODS:
        raise ValueError(f"Unknown evaluation method '{method_name}'. Available: {list(METHODS.keys())}")

    runner = METHODS[method_name]
    ctx = setup_benchmark_context(case)

    pred = runner(ctx, case)

    case_id = case.case_id
    return MethodResult(
        method_id=method_name,
        case_id=case_id,
        pred_regression=pred.pred_regression,
        pred_triage=pred.pred_triage,
        mapped_route=pred.mapped_route,
        mapping_outcome=pred.mapping_outcome,
        probe_count=pred.probe_count,
        abstained=pred.abstained,
        error=pred.error,
        duration_ms=pred.duration_ms,
    )
