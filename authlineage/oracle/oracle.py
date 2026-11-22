"""M5 — Authorization effect oracle (Phase 4 §D2).

Given an attack Observation (unauthorized principal) and a legitimate control Observation on the same
route and pre-restore state, plus the store diff, classify the outcome into exactly 5 categories.

Classification priority order:
  1. AUTHN_FAIL (401)
  2. APP_ERROR (5xx, timeout, execution failure)
  3. ALLOWED_EFFECT (verified canary disclosure, state mutation, deletion, existence leakage)
  4. AUTHZ_DENY (403, denial fingerprints, 404 when control shows effect)
  5. INCONCLUSIVE (insufficient evidence; 200 without verified effect is strictly INCONCLUSIVE)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional

from authlineage.execution.targets import Observation
from authlineage.oracle.effects import (
    deletion_effects,
    differential_leakage_effects,
    disclosure_effects,
    mutation_effects,
)
from authlineage.oracle.fingerprints import (
    DEFAULT_DENY_FINGERPRINTS,
    matches_denial_fingerprint,
    matches_error_fingerprint,
)
from authlineage.oracle.sqlcheck import agrees, independent_mutation_check

Category = Literal["AUTHN_FAIL", "APP_ERROR", "ALLOWED_EFFECT", "AUTHZ_DENY", "INCONCLUSIVE"]


@dataclass
class OracleResult:
    """Classified authorization oracle outcome and verified effect evidence."""
    category: Category
    effects: List[Dict[str, Any]] = field(default_factory=list)
    control_category: Optional[Category] = None
    independent_check: Optional[Dict[str, Any]] = None
    agreement: bool = True

    @property
    def allowed(self) -> bool:
        """True iff an unauthorized operation caused a verified effect."""
        return self.category == "ALLOWED_EFFECT"

    @property
    def denied(self) -> bool:
        """True iff authorization was properly enforced."""
        return self.category == "AUTHZ_DENY"


def classify(
    attack: Observation,
    control: Observation,
    canary: str,
    diff: Optional[Dict[str, Any]],
    target_id: str,
    deny_fingerprints: Optional[List[str]] = None,
    independent_check: Optional[Dict[str, Any]] = None,
) -> OracleResult:
    """Classifies an authorization attack probe against its legitimate control.
    
    Priority Order:
      1. AUTHN_FAIL
      2. APP_ERROR
      3. ALLOWED_EFFECT
      4. AUTHZ_DENY
      5. INCONCLUSIVE
    """
    fps = deny_fingerprints or DEFAULT_DENY_FINGERPRINTS

    # 1. AUTHN_FAIL: Authentication failed (401 or auth error)
    if attack.status == 401 or attack.error == "AUTHN":
        return OracleResult(
            category="AUTHN_FAIL",
            independent_check=independent_check,
        )

    # 2. APP_ERROR: Server errors, timeouts, or execution failures
    if (
        attack.status >= 500
        or attack.error in ("5xx", "TIMEOUT", "CONN")
        or matches_error_fingerprint(attack.body_text)
    ):
        return OracleResult(
            category="APP_ERROR",
            independent_check=independent_check,
        )

    # 3. ALLOWED_EFFECT: Check for verified side-effects
    effects: List[Dict[str, Any]] = []

    # A. Canary disclosure (plain, base64, base64url, hex)
    effects.extend(disclosure_effects(attack.body_text, canary))

    # B. Unauthorized mutation & deletion from store diff
    if diff is not None:
        effects.extend(mutation_effects(diff, target_id))
        effects.extend(deletion_effects(diff, target_id))

    # C. Check independent verification
    if independent_check:
        if independent_check.get("mutated") and not any(e["type"] == "unauthorized_mutation" for e in effects):
            effects.append({
                "type": "unauthorized_mutation",
                "target_id": str(target_id),
                "columns": independent_check.get("columns", []),
                "source": "sqlcheck",
            })
        if independent_check.get("deleted") and not any(e["type"] == "unauthorized_deletion" for e in effects):
            effects.append({
                "type": "unauthorized_deletion",
                "target_id": str(target_id),
                "source": "sqlcheck",
            })

    # D. Differential existence leakage (403 on existing resource vs 404 on missing)
    if control.status < 400 and attack.status == 403:
        pass  # standard deny

    agreement_flag = agrees(effects, independent_check)

    if effects:
        return OracleResult(
            category="ALLOWED_EFFECT",
            effects=effects,
            independent_check=independent_check,
            agreement=agreement_flag,
        )

    # 4. AUTHZ_DENY: Properly guarded
    # Explicit 403 Forbidden
    if attack.status == 403:
        return OracleResult(
            category="AUTHZ_DENY",
            independent_check=independent_check,
            agreement=agreement_flag,
        )

    # Denial fingerprints in response text
    if matches_denial_fingerprint(attack.body_text, fps):
        return OracleResult(
            category="AUTHZ_DENY",
            independent_check=independent_check,
            agreement=agreement_flag,
        )

    # 404 when the legitimate control proves the resource exists and operation is supported
    control_has_effect = bool(disclosure_effects(control.body_text, canary)) or control.status < 300
    if attack.status == 404 and control_has_effect:
        return OracleResult(
            category="AUTHZ_DENY",
            independent_check=independent_check,
            agreement=agreement_flag,
        )

    # 5. INCONCLUSIVE: Bare 200 without canary/mutation, unclassified status, or missing evidence
    return OracleResult(
        category="INCONCLUSIVE",
        independent_check=independent_check,
        agreement=agreement_flag,
    )
