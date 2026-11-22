"""AuthLineage pipeline + baselines + ablations, evaluated per benchmark Case.

Every method returns a Prediction. 'Detection' = predicts a security regression is present. The full
system additionally produces a 4-class triage label. Methods share the same inputs (witness, later-release
routes, oracle) for fair comparison (Phase 4 §F2).
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from typing import Optional

from authlineage.benchmark.appgen import ReleaseSpec, make_app, seed_store
from authlineage.benchmark.cases import Case
from authlineage.adapters.base import routes_from_werkzeug_map
from authlineage.core.models import Principal
from authlineage.execution.executor import InProcessTarget
from authlineage.oracle.oracle import classify as oracle_classify
from authlineage.sre import sre
from authlineage.triage.triage import Evidence, classify as triage_classify
from authlineage.witness.witness import AuthzClass, OpDescriptor, build_witness


@dataclass
class Prediction:
    pred_regression: bool
    pred_triage: Optional[str] = None
    mapped_route: Optional[str] = None
    mapping_outcome: Optional[str] = None


def _target(spec: ReleaseSpec, canary: str, target_id: str):
    store = seed_store()
    store.docs[target_id]["secret"] = canary
    return store, InProcessTarget(make_app(spec, store), store)


ATTACK = [AuthzClass("other-tenant", "t1-owner", None), AuthzClass("same-tenant-other", "t0-other", None)]
LEGIT = AuthzClass("owner", "t0-owner", None)
OP = OpDescriptor(kind="read", resource_type="doc", transition_class="none")


def setup(case: Case):
    canary = "cnry_" + f"{case.seed:04d}" + "aa" * 14
    tid = case.target_id
    sv, tv = _target(case.vuln_spec, canary, tid)
    sf, tf = _target(case.fixed_spec, canary, tid)
    sl, tl = _target(case.later_spec, canary, tid)
    attack = [AuthzClass(a.label, a.principal_uid, tid) for a in ATTACK]
    legit = AuthzClass(LEGIT.label, LEGIT.principal_uid, tid)
    witness = build_witness(tv, tf, "GET", "/api/docs/{id}", OP, legit, attack, canary, tid)
    later_app = make_app(case.later_spec, sl)
    routes = [(r.method, r.path_template) for r in routes_from_werkzeug_map(later_app.url_map.iter_rules())
              if "/api/" in r.path_template and r.method in ("GET", "POST", "PUT", "DELETE")]
    return dict(canary=canary, tid=tid, witness=witness, later_target=tl, later_store=sl, routes=routes)


def _relaxed_on(target, route_method: str, route_path: str, witness) -> bool:
    """True if any flip-set class is ALLOWED on this later-release route (oracle)."""
    tid = witness.target_id
    path = re.sub(r"\{[^}]+\}", tid, route_path)
    base = target.snapshot()
    for cls in witness.flip_set:
        target.restore(base)   # Phase 4 §D2: each probe starts from a restored snapshot
        p = Principal(label=cls.label, username=cls.principal_uid, auth_kind="none")
        if route_method == "POST" and "bulk" in route_path:
            attack = target.send("POST", route_path, p, body={"ids": [tid]})
        else:
            attack = target.send(route_method, path, p)
        before = target.snapshot()
        diff = None
        control = target.send("GET", f"/api/docs/{tid}", Principal(label="owner", username="t0-owner", auth_kind="none"))
        r = oracle_classify(attack, control, witness.canary, diff, tid)
        target.restore(base)
        if r.allowed:
            return True
    return False


# --------------------------------------------------------------------------- methods
def method_full(ctx, case: Case, strictness: str = "default", use_sre=True, use_triage=True) -> Prediction:
    w = ctx["witness"]
    if not w.buildable:
        return Prediction(False, "INSUFFICIENT", None, "witness-unbuildable")
    if use_sre:
        res = sre.match(ctx["later_target"], w, ctx["routes"])
        outcome = res.outcome
        mapped = [(c.method, c.path) for c in (res.matched or res.weak)]
    else:
        outcome, mapped = "MATCHED", [("GET", "/api/docs/{id}")]   # ablation: original route only
    if outcome in ("ABSTAIN",):
        return Prediction(False, "INSUFFICIENT", None, outcome)
    relaxed_routes = [p for m, p in mapped if _relaxed_on(ctx["later_target"], m, p, w)]
    relaxed = bool(relaxed_routes)
    # report the route carrying the regression if one was found, else the first matched route
    mapped_route = relaxed_routes[0] if relaxed_routes else (mapped[0][1] if mapped else None)
    if not use_triage:
        return Prediction(relaxed, "REGRESSION" if relaxed else "NO_RELAXATION", mapped_route, outcome)
    ev = Evidence(mapping_outcome=outcome, relaxed=relaxed, **case.evidence)
    t = triage_classify(ev, strictness=strictness)
    return Prediction(t.label == "REGRESSION", t.label, mapped_route, outcome)


def method_no_sre(ctx, case): return method_full(ctx, case, use_sre=False)
def method_no_triage(ctx, case): return method_full(ctx, case, use_triage=False)


def method_b1_poc(ctx, case: Case) -> Prediction:
    """Replay the recorded PoC on the EXACT original route only."""
    w = ctx["witness"]
    relaxed = _relaxed_on(ctx["later_target"], "GET", "/api/docs/{id}", w) if w.buildable else False
    return Prediction(relaxed, "REGRESSION" if relaxed else "NO_RELAXATION", "/api/docs/{id}", "poc")


def method_b2_diff(ctx, case: Case) -> Prediction:
    """Differential replay: run flip classes on ALL later routes, alarm on any allowed (no triage)."""
    w = ctx["witness"]
    relaxed = any(_relaxed_on(ctx["later_target"], m, p, w) for m, p in ctx["routes"]) if w.buildable else False
    return Prediction(relaxed, "REGRESSION" if relaxed else "NO_RELAXATION", None, "diff-all")


def method_b3_static(ctx, case: Case) -> Prediction:
    """Static path-similarity mapping: pick the later route whose path is most similar to the original."""
    w = ctx["witness"]
    orig = "/api/docs/{id}"
    best, bestsim = None, -1.0
    for m, p in ctx["routes"]:
        sim = difflib.SequenceMatcher(None, orig, p).ratio()
        if sim > bestsim:
            best, bestsim = (m, p), sim
    relaxed = _relaxed_on(ctx["later_target"], best[0], best[1], w) if (best and w.buildable) else False
    return Prediction(relaxed, "REGRESSION" if relaxed else "NO_RELAXATION", best[1] if best else None, "static")


def method_b5_effectkind(ctx, case: Case) -> Prediction:
    """Effect-kind-only CGT: map to any route whose legit probe yields a read effect, alarm if relaxed."""
    w = ctx["witness"]
    from authlineage.sre.sre import _effect_of
    mapped = []
    for m, p in ctx["routes"]:
        if not re.search(r"\{[^}]+\}", p):
            continue
        kind, *_ = _effect_of(ctx["later_target"], m, re.sub(r"\{[^}]+\}", w.target_id, p), "t0-owner", w.canary, w.target_id)
        if kind == "read":
            mapped.append((m, p))
    relaxed = any(_relaxed_on(ctx["later_target"], m, p, w) for m, p in mapped) if w.buildable else False
    return Prediction(relaxed, "REGRESSION" if relaxed else "NO_RELAXATION", mapped[0][1] if mapped else None, "effectkind")


METHODS = {
    "AL-full": method_full,
    "AL-no-SRE": method_no_sre,
    "AL-no-triage": method_no_triage,
    "B1-PoC": method_b1_poc,
    "B2-diff": method_b2_diff,
    "B3-static": method_b3_static,
    "B5-effectkind": method_b5_effectkind,
}
