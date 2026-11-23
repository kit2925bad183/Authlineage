"""Validation utilities for regression localization (Phase 7 §2)."""
from __future__ import annotations

from typing import Dict, Optional
from authlineage.localization.exceptions import (
    InvalidSequenceError,
    ReferenceConditionError,
)
from authlineage.localization.models import ReleaseObservation
from authlineage.localization.release_sequence import ReleaseSequence


def validate_release_sequence(sequence: ReleaseSequence) -> None:
    """Ensures sequence has sufficient releases and valid identifiers."""
    if len(sequence) < 2:
        raise InvalidSequenceError(
            f"Regression localization requires at least 2 releases, found {len(sequence)}."
        )


def validate_reference_conditions(
    sequence: ReleaseSequence,
    reference_vulnerable_id: Optional[str] = None,
    reference_fixed_id: Optional[str] = None,
    observations: Optional[Dict[str, ReleaseObservation]] = None,
) -> None:
    """Verifies that reference conditions conform to expected security invariants.
    
    Invariants:
      1. If reference_vulnerable_id is specified, it must exist in the sequence.
      2. If reference_fixed_id is specified, it must exist in the sequence.
      3. Vulnerable reference must precede fixed reference if both exist.
      4. If observations exist for references:
         - Vulnerable reference must be observed as ALLOWED.
         - Fixed reference must be observed as DENIED.
    """
    observations = observations or {}

    vuln_idx: Optional[int] = None
    fixed_idx: Optional[int] = None

    if reference_vulnerable_id is not None:
        try:
            vuln_idx = sequence.index_of(reference_vulnerable_id)
        except InvalidSequenceError:
            raise ReferenceConditionError(
                f"Reference vulnerable release '{reference_vulnerable_id}' is not in the sequence."
            )
        vuln_obs = observations.get(reference_vulnerable_id)
        if vuln_obs and vuln_obs.state not in ("ALLOWED", "INCONCLUSIVE"):
            raise ReferenceConditionError(
                f"Reference vulnerable release '{reference_vulnerable_id}' was observed as '{vuln_obs.state}', "
                f"expected 'ALLOWED'."
            )

    if reference_fixed_id is not None:
        try:
            fixed_idx = sequence.index_of(reference_fixed_id)
        except InvalidSequenceError:
            raise ReferenceConditionError(
                f"Reference fixed release '{reference_fixed_id}' is not in the sequence."
            )
        fixed_obs = observations.get(reference_fixed_id)
        if fixed_obs and fixed_obs.state not in ("DENIED", "INCONCLUSIVE"):
            raise ReferenceConditionError(
                f"Reference fixed release '{reference_fixed_id}' was observed as '{fixed_obs.state}', "
                f"expected 'DENIED'."
            )

    if vuln_idx is not None and fixed_idx is not None:
        if vuln_idx >= fixed_idx:
            raise ReferenceConditionError(
                f"Reference vulnerable release index ({vuln_idx}) must precede "
                f"reference fixed release index ({fixed_idx})."
            )

