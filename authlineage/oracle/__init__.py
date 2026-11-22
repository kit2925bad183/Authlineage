"""AuthLineage Authorization Effect Oracle Package.

Provides 5-category outcome classification, canary disclosure checks, state mutation diffing,
and independent SQL verification.
"""
from authlineage.oracle.effects import (
    deletion_effects,
    differential_leakage_effects,
    disclosure_effects,
    mutation_effects,
)
from authlineage.oracle.fingerprints import (
    DEFAULT_DENY_FINGERPRINTS,
    DEFAULT_ERROR_FINGERPRINTS,
    matches_denial_fingerprint,
    matches_error_fingerprint,
)
from authlineage.oracle.oracle import Category, OracleResult, classify
from authlineage.oracle.sqlcheck import (
    IndependentCheckResult,
    agrees,
    independent_mutation_check,
)

__all__ = [
    "Category",
    "OracleResult",
    "classify",
    "disclosure_effects",
    "mutation_effects",
    "deletion_effects",
    "differential_leakage_effects",
    "DEFAULT_DENY_FINGERPRINTS",
    "DEFAULT_ERROR_FINGERPRINTS",
    "matches_denial_fingerprint",
    "matches_error_fingerprint",
    "IndependentCheckResult",
    "agrees",
    "independent_mutation_check",
]

