"""M4 — Semantic Route Equivalence (Phase 4 §B).

Match a fixed route's protected operation to candidate routes in a later release using BEHAVIOURAL
evidence from legitimate-principal probes only (non-circularity: attack outcomes never inform matching).

Hard constraints: method compatibility, resource-identity binding, effect-kind equality, transition-class
equality. Soft score (calibrated): column-set similarity + response-schema similarity. Outcome is an
explicit typed value, and 'not found' is never silently read as 'no regression' (ABSTAIN / NOT_FOUND).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal, Optional

from authlineage.core.models import Principal
from authlineage.witness.witness import Witness

Decision = Literal["MATCH", "WEAK", "REJECT", "UNKNOWN"]
Outcome = Literal["MATCHED", "MATCHED_WEAK", "NOT_FOUND_VERIFIED", "ABSTAIN"]

METHOD_CLASS = {
    "read": {"GET", "HEAD", "POST"}, "list": {"GET", "POST"},
    "update": {"PUT", "PATCH", "POST"}, "delete": {"DELETE", "POST"}, "create": {"POST", "PUT"},
    "action": {"POST", "PUT", "PATCH", "DELETE", "GET"},
}

DEFAULT_WEIGHTS = {"cols": 0.6, "schema": 0.4}
DEFAULT_TAU = 0.5


@dataclass
class Candidate:
    method: str
    path: str
    e1_method: bool = False
    e2_identity: Optional[bool] = None       # None = could not instantiate -> UNKNOWN
    e5_effect: bool = False
    e6_transition_hard: bool = False
    e6_cols: float = 0.0
    e4_schema: float = 0.0
    score: float = 0.0
    hard: bool = False
    decision: Decision = "UNKNOWN"
    detail: str = ""


@dataclass
class MappingResult:
    outcome: Outcome
    matched: list[Candidate] = field(default_factory=list)
    weak: list[Candidate] = field(default_factory=list)
    all_candidates: list[Candidate] = field(default_factory=list)
    reason: str = ""


def _legit(uid: str) -> Principal:
    return Principal(label=uid, username=uid, auth_kind="none")


def _effect_of(target, method: str, path_concrete: str, uid: str, canary: str, target_id: str,
               bulk_ids=None):
    """Return (effect_kind, transition_class, changed_cols, disclosed, schema_keys, created) for a legit probe."""
    from authlineage.oracle.oracle import disclosure_effects
    before = target.snapshot()
    body = {"ids": bulk_ids} if bulk_ids is not None else None
    obs = target.send(method, path_concrete, _legit(uid), body=body)
    after = target.snapshot()
    diff = target.store.diff(before, after)
    target.restore(before)   # Phase 4 §D2: restore state after every probe
    disclosed = bool(disclosure_effects(obs.body_text, canary))
    created = diff.get("created", [])
    deleted = target_id in diff.get("deleted", [])
    changed = next((c["columns"] for c in diff.get("changed", []) if c["id"] == target_id), [])
    if deleted:
        kind, trans = "delete", "hard-delete"
    elif created:
        kind, trans = "create", "none"
    elif changed:
        kind, trans = "update", "field-update"
    elif disclosed or obs.status < 300:
        kind, trans = "read", "none"
    else:
        kind, trans = "none", "none"
    schema_keys = set()
    if isinstance(obs.json, dict):
        schema_keys = set(obs.json.keys())
    return kind, trans, changed, disclosed, schema_keys, created


def match(target, witness: Witness, candidates: list[tuple[str, str]],
          weights: dict = None, tau: float = DEFAULT_TAU) -> MappingResult:
    """Match ``witness`` against candidate (method, path_template) routes in a later release."""
    weights = weights or DEFAULT_WEIGHTS
    op = witness.op
    uid = witness.legit.principal_uid
    tid = witness.target_id
    # reference effect of the ORIGINAL operation (from a legit probe on the original route in THIS release
    # is not available cross-release; we use the op descriptor as the reference).
    ref_kind, ref_trans = op.kind, op.transition_class
    ref_schema = {"id", "owner_id", "tenant", "state", "title", "secret"}  # doc schema

    results: list[Candidate] = []
    for method, path in candidates:
        c = Candidate(method=method, path=path)
        c.e1_method = method.upper() in METHOD_CLASS.get(op.kind, set())
        if not c.e1_method:
            c.decision = "REJECT"; c.detail = "method incompatible"; results.append(c); continue
        is_bulk = bool(re.search(r"bulk|batch|export", path, re.I)) and method.upper() == "POST"
        if not re.search(r"\{[^}]+\}", path) and not is_bulk:
            # route takes no path parameter and is not a bulk endpoint -> cannot instantiate -> UNKNOWN
            c.e2_identity = None; c.decision = "UNKNOWN"; c.detail = "no path param"; results.append(c); continue
        if is_bulk:
            # Phase 4 §B2.3: probe the bulk route with the single target id in its body.
            kind, trans, cols, disclosed, schema, created = _effect_of(
                target, method, path, uid, witness.canary, tid, bulk_ids=[tid])
            c.e2_identity = disclosed and (op.kind in ("read", "list"))
            c.detail = "bulk"
            c.e5_effect = (kind == ref_kind)
            c.e6_transition_hard = (trans == ref_trans)
            c.e6_cols = 1.0
            c.e4_schema = len(schema & ref_schema) / max(1, len(schema | ref_schema)) if schema else 0.0
            c.e1_method = True
            c.hard = bool(c.e2_identity and c.e5_effect and c.e6_transition_hard)
            if not c.hard:
                c.decision = "REJECT"
            else:
                c.score = weights["cols"] * c.e6_cols + weights["schema"] * c.e4_schema
                c.decision = "MATCH" if c.score >= tau else "WEAK"
            results.append(c); continue
        path_concrete = re.sub(r"\{[^}]+\}", tid, path)
        kind, trans, cols, disclosed, schema, created = _effect_of(target, method, path_concrete, uid, witness.canary, tid)
        # identity binding: the legit probe touches the SAME canary object
        if op.kind == "read":
            c.e2_identity = disclosed
        elif op.kind in ("update", "delete"):
            c.e2_identity = bool(cols) or (tid not in [x for x in [] ]) or kind == op.kind
            # for delete, the row disappears; for update, cols changed -> same object
            c.e2_identity = (kind == op.kind)
        else:
            c.e2_identity = (kind == op.kind)
        c.e5_effect = (kind == ref_kind)
        c.e6_transition_hard = (trans == ref_trans)
        c.e6_cols = 1.0 if not ref_trans or ref_trans == "none" else (
            len(set(cols)) > 0 and 1.0 or 0.0)
        c.e4_schema = len(schema & ref_schema) / max(1, len(schema | ref_schema)) if schema else 0.0
        c.hard = bool(c.e1_method and c.e2_identity and c.e5_effect and c.e6_transition_hard)
        if c.e2_identity is None:
            c.decision = "UNKNOWN"
        elif not c.hard:
            c.decision = "REJECT"
            c.detail = (f"hard fail: method={c.e1_method} identity={c.e2_identity} "
                        f"effect={c.e5_effect}({kind} vs {ref_kind}) transition={c.e6_transition_hard}({trans} vs {ref_trans})")
        else:
            c.score = weights["cols"] * c.e6_cols + weights["schema"] * c.e4_schema
            c.decision = "MATCH" if c.score >= tau else "WEAK"
            c.detail = f"score={c.score:.2f} (cols={c.e6_cols}, schema={c.e4_schema:.2f})"
        results.append(c)

    matched = [c for c in results if c.decision == "MATCH"]
    weak = [c for c in results if c.decision == "WEAK"]
    unknown = [c for c in results if c.decision == "UNKNOWN"]
    if matched:
        return MappingResult("MATCHED", matched=sorted(matched, key=lambda x: -x.score), weak=weak, all_candidates=results)
    if weak:
        return MappingResult("MATCHED_WEAK", weak=weak, all_candidates=results)
    if unknown:
        return MappingResult("ABSTAIN", all_candidates=results, reason=f"{len(unknown)} uninstantiable candidate(s)")
    return MappingResult("NOT_FOUND_VERIFIED", all_candidates=results,
                         reason="all candidates rejected; operation not found on known surface")
