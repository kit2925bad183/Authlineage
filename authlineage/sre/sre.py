"""M4 — Semantic Route Equivalence (SRE) Subsystem (Phase 5).

Matches a fixed route's protected operation against candidate routes in a later release
using BEHAVIORAL evidence from LEGITIMATE-principal probes only.

Hard constraints:
  - E1: Method compatibility
  - E2: Resource-identity binding
  - E5: Effect-kind equality
  - E6: Transition-class equality

Soft scoring:
  - E4: Response schema similarity
  - Column-set similarity for mutations
  - Weighted score S = Σ (w_i * e_i)

Typed outcomes:
  - MATCHED
  - MATCHED_WEAK
  - NOT_FOUND_VERIFIED
  - ABSTAIN
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set, Tuple

from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal
from authlineage.execution.targets import ExecutionTarget
from authlineage.sre.constraints import (
    METHOD_CLASS,
    check_effect_equality,
    check_method_compatibility,
    check_resource_identity,
    check_transition_equality,
)
from authlineage.sre.models import Candidate, Decision, MappingResult, Outcome
from authlineage.sre.normalizer import (
    build_bulk_payload,
    instantiate_path,
    is_bulk_route,
)
from authlineage.sre.probing import (
    RecordingExecutionTarget,
    _principal_from_uid,
    probe_candidate_legitimate,
)
from authlineage.sre.scoring import (
    DEFAULT_THRESHOLD,
    DEFAULT_WEIGHTS,
    calculate_score,
    compute_column_similarity,
    compute_schema_similarity,
    validate_weights,
)
from authlineage.witness.witness import Witness

DEFAULT_DOCUMENT_SCHEMA: Set[str] = {"id", "owner_id", "tenant", "state", "title", "secret"}


def _effect_of(target: ExecutionTarget, method: str, path_concrete: str, uid: str, canary: str, target_id: str, bulk_ids=None):
    """Return (effect_kind, transition_class, changed_cols, disclosed, schema_keys, created) for a legit probe."""
    kind, trans, cols, disclosed, schema, created, status, failure = probe_candidate_legitimate(
        target=target,
        method=method,
        path_concrete=path_concrete,
        principal=_principal_from_uid(uid),
        canary=canary,
        target_id=target_id,
        bulk_ids=bulk_ids,
    )
    return kind, trans, cols, disclosed, schema, created


def match(
    target: ExecutionTarget,
    witness: Witness,
    candidates: List[Tuple[str, str]],
    weights: Optional[Dict[str, float]] = None,
    tau: float = DEFAULT_THRESHOLD,
    context: Optional[Dict[str, str]] = None,
    reference_schema: Optional[Set[str]] = None,
) -> MappingResult:
    """Matches a witness against candidate (method, path_template) routes in a later release.
    
    Security & Integrity Guarantee:
      Uses LEGITIMATE principals only. No attack principal is ever dispatched.
    """
    weights = validate_weights(weights or DEFAULT_WEIGHTS)
    op = witness.op
    uid = witness.legit.principal_uid
    tid = witness.target_id
    canary = witness.canary

    ref_kind = op.kind
    ref_trans = op.transition_class or "none"
    ref_schema = reference_schema or DEFAULT_DOCUMENT_SCHEMA

    legit_principal = _principal_from_uid(uid)

    results: List[Candidate] = []

    for method, path in candidates:
        m_upper = method.upper()
        c = Candidate(method=m_upper, path=path)

        # 1. Pre-execution Method Check (E1 Preliminary)
        is_bulk = is_bulk_route(m_upper, path)
        if not check_method_compatibility(m_upper, op.kind, is_bulk=is_bulk):
            c.e1_method = False
            c.decision = "REJECT"
            c.detail = f"method {m_upper} incompatible with operation {op.kind}"
            c.rejection_reasons.append("e1_method_incompatible")
            results.append(c)
            continue

        # 2. Path Instantiation & Parameter Binding
        bulk_ids: Optional[List[str]] = None
        if is_bulk:
            concrete_path = path
            bulk_ids = [tid]
            c.detail = "bulk_endpoint"
        else:
            concrete_path, bound_param = instantiate_path(path, tid, context)
            if concrete_path is None:
                # Path takes no parameter and is not bulk, or missing required nested context -> UNKNOWN
                c.e2_identity = None
                c.decision = "UNKNOWN"
                c.detail = f"cannot instantiate path ({bound_param})"
                c.rejection_reasons.append(f"uninstantiable_{bound_param}")
                results.append(c)
                continue

        c.concrete_path = concrete_path

        # 3. Legitimate Probing
        kind, trans, cols, disclosed, schema, created, status, failure = probe_candidate_legitimate(
            target=target,
            method=m_upper,
            path_concrete=concrete_path,
            principal=legit_principal,
            canary=canary,
            target_id=tid,
            bulk_ids=bulk_ids,
        )

        c.observed_kind = kind
        c.observed_transition = trans
        c.observed_columns = cols
        c.disclosed_canary = disclosed
        c.schema_keys = schema

        # If legitimate control failed (app crash or unexpected denial on owner), ABSTAIN rather than false negative
        if failure is not None:
            c.e2_identity = None
            c.decision = "UNKNOWN"
            c.detail = f"legitimate control failed: {failure}"
            c.rejection_reasons.append("legitimate_control_failed")
            results.append(c)
            continue

        # 4. Evaluate Hard Constraints
        c.e1_method = check_method_compatibility(m_upper, op.kind, is_bulk=is_bulk, observed_kind=kind)
        c.e2_identity = check_resource_identity(
            op_kind=op.kind,
            target_id=tid,
            canary=canary,
            disclosed=disclosed,
            changed_cols=cols,
            deleted=(tid in created or kind == "delete"),
            created_ids=created,
            observed_kind=kind,
        )
        c.e5_effect = check_effect_equality(ref_kind, kind)
        c.e6_transition_hard = check_transition_equality(ref_trans, trans)

        c.hard = bool(c.e1_method and (c.e2_identity is True) and c.e5_effect and c.e6_transition_hard)

        # 5. Decision & Scoring
        if c.e2_identity is None:
            c.decision = "UNKNOWN"
            c.detail = "resource identity could not be bound"
        elif not c.hard:
            c.decision = "REJECT"
            c.detail = (
                f"hard fail: method={c.e1_method} identity={c.e2_identity} "
                f"effect={c.e5_effect}({kind} vs {ref_kind}) transition={c.e6_transition_hard}({trans} vs {ref_trans})"
            )
            reasons = []
            if not c.e1_method:
                reasons.append("method")
            if not c.e2_identity:
                reasons.append("identity")
            if not c.e5_effect:
                reasons.append(f"effect({kind}!={ref_kind})")
            if not c.e6_transition_hard:
                reasons.append(f"transition({trans}!={ref_trans})")
            c.rejection_reasons = reasons
        else:
            # All hard constraints passed! Calculate soft evidence
            c.e6_cols = compute_column_similarity(cols, getattr(op, "columns", None), ref_trans)
            c.e4_schema = compute_schema_similarity(schema, ref_schema)
            c.score = calculate_score(c.e4_schema, c.e6_cols, weights)

            if c.score >= tau:
                c.decision = "MATCH"
            else:
                c.decision = "WEAK"
            c.detail = f"score={c.score:.2f} (cols={c.e6_cols:.2f}, schema={c.e4_schema:.2f})"

        results.append(c)

    # 6. Aggregate Outcome
    matched = [c for c in results if c.decision == "MATCH"]
    weak = [c for c in results if c.decision == "WEAK"]
    unknown = [c for c in results if c.decision == "UNKNOWN"]

    if matched:
        return MappingResult(
            outcome="MATCHED",
            matched=sorted(matched, key=lambda x: -x.score),
            weak=weak,
            all_candidates=results,
            reason=f"Found {len(matched)} strong semantic match(es)",
        )

    if weak:
        return MappingResult(
            outcome="MATCHED_WEAK",
            weak=sorted(weak, key=lambda x: -x.score),
            all_candidates=results,
            reason=f"Found {len(weak)} weak semantic candidate(s) below threshold {tau}",
        )

    if unknown:
        return MappingResult(
            outcome="ABSTAIN",
            all_candidates=results,
            reason=f"{len(unknown)} uninstantiable or indeterminate candidate(s); abstaining to prevent false negatives",
        )

    return MappingResult(
        outcome="NOT_FOUND_VERIFIED",
        all_candidates=results,
        reason="All candidate routes were evaluated and rejected by hard or soft constraints",
    )
