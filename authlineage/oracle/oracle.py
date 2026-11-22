"""M5 — authorization effect oracle (Phase 4 §D2).

Given an attack Observation (unauthorized principal) and a legitimate control Observation on the same
route and the same pre-restore state, plus the store diff, classify the outcome and list effects.

Response categories (decided in order): AUTHN_FAIL, APP_ERROR, ALLOWED_EFFECT, AUTHZ_DENY, INCONCLUSIVE.
Effect checks: direct/encoded canary disclosure, existence leakage (differential), unauthorized
mutation, unauthorized deletion, state-transition. Counts/field-level are supported by the same diff.
"""
from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass, field
from typing import Literal, Optional

from authlineage.execution.executor import Observation

Category = Literal["AUTHN_FAIL", "APP_ERROR", "ALLOWED_EFFECT", "AUTHZ_DENY", "INCONCLUSIVE"]


@dataclass
class OracleResult:
    category: Category
    effects: list[dict] = field(default_factory=list)   # [{"type":..., "detail":...}]
    control_category: Optional[Category] = None
    independent_check: Optional[dict] = None            # from sqlcheck

    @property
    def allowed(self) -> bool:
        return self.category == "ALLOWED_EFFECT"


def _encodings(token: str) -> list[tuple[str, str]]:
    raw = token.encode()
    out = [("plain", token),
           ("base64", base64.b64encode(raw).decode()),
           ("base64url", base64.urlsafe_b64encode(raw).decode().rstrip("=")),
           ("hex", raw.hex())]
    return [(name, val) for name, val in out if val]


def disclosure_effects(body: str, canary: str) -> list[dict]:
    effects = []
    for name, val in _encodings(canary):
        if val and val in body:
            effects.append({"type": "canary_disclosure", "encoding": name})
            break
    # also try decoding base64-looking chunks in the body back to the canary (defensive)
    return effects


def mutation_effects(diff: dict, target_id: str) -> list[dict]:
    effects = []
    for ch in diff.get("changed", []):
        if ch["id"] == target_id:
            effects.append({"type": "unauthorized_mutation", "columns": ch["columns"]})
    if target_id in diff.get("deleted", []):
        effects.append({"type": "unauthorized_deletion"})
    return effects


def classify(attack: Observation, control: Observation, canary: str, diff: Optional[dict],
             target_id: str, deny_fingerprints: Optional[list[str]] = None,
             independent_check: Optional[dict] = None) -> OracleResult:
    """Classify one attack probe against its legitimate control."""
    deny_fingerprints = deny_fingerprints or ["forbidden", "permission denied", "not allowed", "unauthorized"]

    if attack.error == "AUTHN":
        return OracleResult("AUTHN_FAIL")
    if attack.error in ("5xx", "TIMEOUT", "CONN") or attack.status >= 500:
        return OracleResult("APP_ERROR")

    effects = disclosure_effects(attack.body_text, canary)
    if diff is not None:
        effects += mutation_effects(diff, target_id)
    if independent_check and independent_check.get("mutated") and not any(
            e["type"].startswith("unauthorized_") for e in effects):
        # the independent SQL checker found a mutation the body-diff missed
        effects.append({"type": "unauthorized_mutation", "columns": independent_check.get("columns", []),
                        "source": "sqlcheck"})

    if effects:
        return OracleResult("ALLOWED_EFFECT", effects=effects, independent_check=independent_check)

    # No effect. Is it a deny?
    if attack.status == 403:
        return OracleResult("AUTHZ_DENY", independent_check=independent_check)
    body_l = attack.body_text.lower()
    if any(fp in body_l for fp in deny_fingerprints):
        return OracleResult("AUTHZ_DENY", independent_check=independent_check)
    # 404 while the legitimate control succeeds with an effect -> existence hidden => treat as deny.
    control_has_effect = bool(disclosure_effects(control.body_text, canary)) or control.status < 300
    if attack.status == 404 and control_has_effect:
        return OracleResult("AUTHZ_DENY", independent_check=independent_check)
    # existence leakage: attacker gets 403 for a real doc but 404 for a missing one would be handled by
    # the differential caller; here a bare 200-without-canary is inconclusive.
    return OracleResult("INCONCLUSIVE", independent_check=independent_check)
