"""Independent mutation and deletion verification subsystem (Phase 4 §D2).

Compares application store state before and after execution through an independent
per-row comparison path, providing objective redundancy for the primary oracle.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class IndependentCheckResult:
    """Structured result of the independent store/SQL state verification."""
    target_id: str
    mutated: bool
    deleted: bool
    columns: List[str] = field(default_factory=list)
    initial_exists: bool = True
    final_exists: bool = True


def independent_mutation_check(
    before: Dict[str, Any],
    after: Dict[str, Any],
    target_id: str,
) -> Dict[str, Any]:
    """Compares the target document before and after probe execution via an independent code path.
    
    Returns:
        dict with keys: 'deleted', 'mutated', 'columns', 'target_id'
    """
    target_str = str(target_id)
    before_docs = before.get("docs", {}) if isinstance(before, dict) else {}
    after_docs = after.get("docs", {}) if isinstance(after, dict) else {}

    b = before_docs.get(target_str)
    a = after_docs.get(target_str)

    # Document was present before and is gone after -> verified deletion
    if b is not None and a is None:
        return {
            "target_id": target_str,
            "deleted": True,
            "mutated": False,
            "columns": [],
        }

    # Document was not present initially
    if b is None:
        return {
            "target_id": target_str,
            "deleted": False,
            "mutated": False,
            "columns": [],
        }

    # Document present in both -> compare field by field
    cols = sorted(k for k in b if b.get(k) != (a or {}).get(k))
    return {
        "target_id": target_str,
        "deleted": False,
        "mutated": bool(cols),
        "columns": cols,
    }


def agrees(main_effects: List[Dict[str, Any]], indep: Optional[Dict[str, Any]]) -> bool:
    """Evaluates whether the primary oracle and independent checker agree on mutations and deletions.
    
    Returns:
        True iff primary oracle verdict matches independent checker verdict.
    """
    if indep is None:
        return True

    main_mut = any(e.get("type") == "unauthorized_mutation" for e in main_effects)
    main_del = any(e.get("type") == "unauthorized_deletion" for e in main_effects)

    return main_mut == bool(indep.get("mutated")) and main_del == bool(indep.get("deleted"))
