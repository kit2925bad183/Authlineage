"""Independent mutation/deletion verification (Phase 4 §D2, fixes Phase 1 issue C2).

The main oracle detects mutations via the store's own ``diff``. This module re-checks mutation and
deletion verdicts through a SEPARATE code path (direct per-row comparison of a deep copy), so an
agreement between the two is not an artefact of one shared implementation.
"""
from __future__ import annotations

from typing import Optional


def independent_mutation_check(before: dict, after: dict, target_id: str) -> dict:
    """Compare the target row before/after by a separate path. Returns {mutated, deleted, columns}."""
    b = before["docs"].get(target_id)
    a = after["docs"].get(target_id)
    if b is not None and a is None:
        return {"deleted": True, "mutated": False, "columns": []}
    if b is None:
        return {"deleted": False, "mutated": False, "columns": []}
    cols = sorted(k for k in b if b.get(k) != (a or {}).get(k))
    return {"deleted": False, "mutated": bool(cols), "columns": cols}


def agrees(main_effects: list[dict], indep: Optional[dict]) -> bool:
    """True if the independent check agrees with the main oracle on mutation/deletion presence."""
    if indep is None:
        return True
    main_mut = any(e["type"] == "unauthorized_mutation" for e in main_effects)
    main_del = any(e["type"] == "unauthorized_deletion" for e in main_effects)
    return main_mut == bool(indep["mutated"]) and main_del == bool(indep["deleted"])
