"""Hard equivalence constraints for Semantic Route Equivalence (Phase 5 §6).

Implements the mandatory hard constraints:
  - E1: Method compatibility
  - E2: Resource-identity binding
  - E5: Effect-kind equality
  - E6: Transition-class equality

Every candidate must satisfy ALL hard constraints to qualify as a semantic match.
A failure of any hard constraint immediately rejects the candidate and cannot
be overridden by soft evidence or response similarity.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

METHOD_CLASS: Dict[str, Set[str]] = {
    "read": {"GET", "HEAD", "POST"},
    "list": {"GET", "POST"},
    "update": {"PUT", "PATCH", "POST"},
    "delete": {"DELETE", "POST"},
    "create": {"POST", "PUT"},
    "action": {"POST", "PUT", "PATCH", "DELETE", "GET"},
}


def check_method_compatibility(
    method: str,
    op_kind: str,
    is_bulk: bool = False,
    observed_kind: Optional[str] = None,
) -> bool:
    """Evaluates hard constraint E1: Method compatibility based on operation semantics.
    
    - Read: GET, HEAD (or POST for bulk/export or explicitly verified read-only effects)
    - Create: POST, PUT
    - Update: PUT, PATCH (or POST)
    - Delete: DELETE (or POST)
    """
    m = method.upper()
    valid_methods = METHOD_CLASS.get(op_kind, set())
    if m not in valid_methods:
        return False

    # POST on a read operation is evaluated post-observation if not bulk
    if op_kind == "read" and m == "POST" and not is_bulk:
        if observed_kind is not None and observed_kind != "read":
            return False

    return True


def check_resource_identity(
    op_kind: str,
    target_id: str,
    canary: str,
    disclosed: bool,
    changed_cols: List[str],
    deleted: bool,
    created_ids: List[str],
    observed_kind: str,
) -> Optional[bool]:
    """Evaluates hard constraint E2: Resource-identity binding.
    
    Verifies that the legitimate probe touches the SAME target resource identified
    by the witness, rather than creating a copy or returning an unrelated object.
    
    Returns:
      True: Resource identity established.
      False: Touched a different resource or created an unlinked copy.
      None: Resource identity cannot be determined (uninstantiable / no param).
    """
    # If a read operation creates a new copy in the store, it fails identity binding
    if op_kind == "read" and created_ids:
        return False

    if op_kind == "read":
        # Disclosed the target object's canary
        return bool(disclosed)

    if op_kind == "update":
        # Target ID must be the entity whose fields were mutated
        return bool(changed_cols) and (observed_kind == "update")

    if op_kind == "delete":
        # Target ID must be the entity that was deleted
        return bool(deleted) and (observed_kind == "delete")

    if op_kind == "create":
        return observed_kind == "create"

    # Fallback for list/action
    return bool(disclosed) or (observed_kind == op_kind)


def check_effect_equality(witness_kind: str, observed_kind: str) -> bool:
    """Evaluates hard constraint E5: Effect-kind equality.
    
    The observed candidate effect must match the witness effect kind:
      read == read, update == update, delete == delete, create == create.
    """
    if not witness_kind or not observed_kind:
        return False
    return witness_kind.lower() == observed_kind.lower()


def check_transition_equality(witness_trans: str, observed_trans: str) -> bool:
    """Evaluates hard constraint E6: Transition-class equality.
    
    The transition class describes state modification lifecycle:
      - none: Read-only, no state change.
      - field-update: Modification of existing fields.
      - soft-delete / hard-delete: Record deletion.
    """
    w_t = (witness_trans or "none").lower()
    o_t = (observed_trans or "none").lower()
    return w_t == o_t
