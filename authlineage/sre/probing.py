"""Candidate route probing engine using LEGITIMATE principals only (Phase 5 §5).

CRITICAL SECURITY & RESEARCH INTEGRITY RULE:
  SRE matching must use LEGITIMATE principals only. Never use unauthorized or
  attack-principal probes to decide whether a candidate route matches the witness.
  
  Equivalence is determined by whether the endpoint executes the same protected
  operation on the same resource under authorized access. It must never depend
  on whether the candidate endpoint is vulnerable or leaky.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple

from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal
from authlineage.execution.targets import ExecutionTarget, Observation, RestorationResult
from authlineage.oracle.effects import disclosure_effects
from authlineage.sre.exceptions import LegitimateControlFailedError


class RecordingExecutionTarget(ExecutionTarget):
    """Execution target spy that logs every probe to verify strict legitimate-only probing."""

    def __init__(self, inner: ExecutionTarget) -> None:
        self.inner = inner
        self.history: List[Dict[str, Any]] = []

    def send(
        self,
        method: str,
        path: str,
        principal: Principal,
        body: Optional[Dict[str, Any]] = None,
    ) -> Observation:
        self.history.append({
            "method": method,
            "path": path,
            "principal_label": principal.label,
            "principal_username": principal.username,
            "auth_kind": principal.auth_kind.value if hasattr(principal.auth_kind, "value") else str(principal.auth_kind),
            "has_body": body is not None,
        })
        return self.inner.send(method=method, path=path, principal=principal, body=body)

    def snapshot(self) -> Any:
        return self.inner.snapshot()

    def restore(self, snap: Any) -> RestorationResult:
        return self.inner.restore(snap)

    def assert_only_legitimate(self, legitimate_uids: Set[str]) -> None:
        """Verifies that NO attack principal was ever dispatched through this target."""
        for call in self.history:
            uid = call["principal_username"] or call["principal_label"]
            if uid not in legitimate_uids and call["principal_label"] not in legitimate_uids:
                raise AssertionError(
                    f"Research Integrity Violation: Unauthorized principal '{uid}' dispatched during SRE matching! "
                    f"Only legitimate principals {legitimate_uids} are permitted."
                )


def _principal_from_uid(uid: str) -> Principal:
    """Builds a legitimate principal object from an identifier."""
    return Principal(label=uid, username=uid, auth_kind=AuthKind.NONE)


def probe_candidate_legitimate(
    target: ExecutionTarget,
    method: str,
    path_concrete: str,
    principal: Principal,
    canary: str,
    target_id: str,
    bulk_ids: Optional[List[str]] = None,
) -> Tuple[str, str, List[str], bool, Set[str], List[str], int, Optional[str]]:
    """Dispatches a legitimate probe against a concrete candidate route and observes side-effects.
    
    Guarantees state restoration after the probe (Phase 4 non-contamination).
    
    Returns:
      (observed_kind, observed_transition, changed_cols, disclosed, schema_keys, created_ids, status_code, failure_reason)
    """
    before = target.snapshot()
    body = {"ids": bulk_ids} if bulk_ids is not None else None

    obs: Optional[Observation] = None
    diff: Dict[str, Any] = {}
    failure_reason: Optional[str] = None

    try:
        obs = target.send(method, path_concrete, principal, body=body)
        after = target.snapshot()

        # Compute store diff if store supports diffing
        if hasattr(target, "store") and hasattr(target.store, "diff") and before is not None and after is not None:
            diff = target.store.diff(before, after)
    finally:
        # Guaranteed restoration of target state
        if before is not None:
            target.restore(before)

    if obs is None:
        return "none", "none", [], False, set(), [], 0, "No observation returned"

    # Check for legitimate control failure (application error or unexpected owner denial)
    if (
        obs.status >= 500
        or obs.status == 0
        or (obs.error and any(k in obs.error for k in ("5xx", "TIMEOUT", "CONN", "CRASH", "ERR")))
    ):
        failure_reason = f"Application error {obs.status}: {obs.error or 'connection/execution failure'}"
        return "none", "none", [], False, set(), [], obs.status, failure_reason

    if obs.status == 403 or obs.status == 401:
        # Legitimate principal was denied on its own resource!
        failure_reason = f"Legitimate principal '{principal.label}' unexpectedly denied (status {obs.status})"
        return "none", "none", [], False, set(), [], obs.status, failure_reason

    # Analyze observed effects
    disclosed = bool(disclosure_effects(obs.body_text, canary))
    created_ids = diff.get("created", [])
    deleted = target_id in diff.get("deleted", [])
    changed_cols = next((c["columns"] for c in diff.get("changed", []) if c.get("id") == target_id), [])

    # Classify observed effect kind and transition class
    if deleted:
        kind, trans = "delete", "hard-delete"
    elif created_ids:
        # Note: If target was read but a new entity was created, it's a create effect (e.g. duplicate endpoint)
        kind, trans = "create", "none"
    elif changed_cols:
        kind, trans = "update", "field-update"
    elif disclosed or obs.status < 300:
        kind, trans = "read", "none"
    else:
        kind, trans = "none", "none"

    schema_keys: Set[str] = set()
    if isinstance(obs.json, dict):
        schema_keys = set(obs.json.keys())
    elif isinstance(obs.json, list) and obs.json and isinstance(obs.json[0], dict):
        schema_keys = set(obs.json[0].keys())

    return kind, trans, changed_cols, disclosed, schema_keys, created_ids, obs.status, None
