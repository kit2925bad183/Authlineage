"""Soft evidence calculation and weighted scoring for SRE (Phase 5 §7).

Implements:
  - E4: Response schema similarity (Jaccard similarity of structural schema keys)
  - Column-set similarity for state mutations
  - Weighted soft evidence score: S = Σ (w_i * e_i)
  - Configurable non-negative weight validation
  - Deterministic threshold evaluation (DEFAULT_THRESHOLD = 0.5)
"""
from __future__ import annotations

from typing import Dict, List, Optional, Set

from authlineage.sre.exceptions import InvalidWeightsError

DEFAULT_WEIGHTS: Dict[str, float] = {"cols": 0.6, "schema": 0.4}
DEFAULT_THRESHOLD: float = 0.5


def validate_weights(weights: Optional[Dict[str, float]]) -> Dict[str, float]:
    """Validates that weights are non-negative and non-zero, normalizing their sum to 1.0."""
    if weights is None:
        return dict(DEFAULT_WEIGHTS)

    for k, v in weights.items():
        if v < 0.0:
            raise InvalidWeightsError(f"Weight '{k}' must be non-negative, got {v}")

    total = sum(weights.values())
    if total <= 0.0:
        raise InvalidWeightsError(f"Total weight sum must be positive, got {total}")

    return {k: v / total for k, v in weights.items()}


def compute_schema_similarity(
    candidate_schema: Set[str],
    reference_schema: Set[str],
) -> float:
    """Computes soft evidence E4: Response schema similarity.
    
    Uses Jaccard similarity across response structure keys.
    Note: Secret canary tokens are NEVER treated as schema features.
    """
    if not candidate_schema or not reference_schema:
        return 0.0

    intersection = candidate_schema & reference_schema
    union = candidate_schema | reference_schema

    if not union:
        return 0.0

    return len(intersection) / len(union)


def compute_column_similarity(
    candidate_cols: List[str],
    reference_cols: Optional[List[str]] = None,
    transition_class: str = "none",
) -> float:
    """Computes column-set similarity for state mutations."""
    trans = (transition_class or "none").lower()

    # For read-only operations, no columns are modified
    if trans == "none":
        return 1.0

    # For delete operations, complete entity deletion is expected
    if "delete" in trans:
        return 1.0

    c_set = set(candidate_cols)

    # If reference column list provided, compute Jaccard similarity
    if reference_cols:
        r_set = set(reference_cols)
        union = c_set | r_set
        if not union:
            return 1.0
        return len(c_set & r_set) / len(union)

    # If no reference specified, return 1.0 if any columns were modified
    return 1.0 if c_set else 0.0


def calculate_score(
    e4_schema: float,
    e6_cols: float,
    weights: Optional[Dict[str, float]] = None,
) -> float:
    """Calculates the weighted soft evidence score S = w_cols * e6_cols + w_schema * e4_schema."""
    w = validate_weights(weights)
    score = (w.get("cols", 0.6) * e6_cols) + (w.get("schema", 0.4) * e4_schema)
    return max(0.0, min(1.0, round(score, 4)))

