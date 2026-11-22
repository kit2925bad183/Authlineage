"""Regression Localization module for AuthLineage (Phase 7 §2)."""
from __future__ import annotations

from authlineage.localization.exceptions import (
    InsufficientObservationsError,
    InvalidSequenceError,
    LocalizationError,
    OracleEvaluationError,
    ReferenceConditionError,
    UnbuildableReleaseError,
)
from authlineage.localization.localize import localize, localize_regression
from authlineage.localization.models import (
    AuthorizationState,
    LocalizationInput,
    LocalizationOutcome,
    LocalizationResult,
    ReleaseObservation,
    TransitionKind,
)
from authlineage.localization.release_sequence import (
    ReleaseSequence,
    ReleaseSequenceItem,
)
from authlineage.localization.strategies import (
    BisectionLocalizationStrategy,
    LinearLocalizationStrategy,
    LocalizationStrategy,
)

__all__ = [
    "AuthorizationState",
    "TransitionKind",
    "LocalizationOutcome",
    "ReleaseObservation",
    "LocalizationInput",
    "LocalizationResult",
    "ReleaseSequenceItem",
    "ReleaseSequence",
    "LocalizationStrategy",
    "BisectionLocalizationStrategy",
    "LinearLocalizationStrategy",
    "localize_regression",
    "LocalizationError",
    "InvalidSequenceError",
    "ReferenceConditionError",
    "UnbuildableReleaseError",
    "InsufficientObservationsError",
    "OracleEvaluationError",
]
