"""Triage mode configurations and borderline evidence policy (Phase 6 §4).

Supports three deterministic triage modes:
  - default: Balanced security triage. Borderline and uncorroborated changes yield UNCERTAIN.
  - strict: High burden of proof. Strict scrutiny of documentary sources; uncorroborated changes yield UNCERTAIN.
  - lenient: Defensive stance. Undocumented, untested relaxations are classified as REGRESSION (R5l).

FUNDAMENTAL SAFETY INVARIANTS PRESERVED IN ALL MODES:
  1. A commit message alone NEVER yields INTENDED.
  2. SRE abstention or failed legitimate control ALWAYS yields INSUFFICIENT.
  3. INTENDED strictly requires BOTH an executable test AND documentation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

TriageModeName = Literal["default", "strict", "lenient"]


@dataclass(frozen=True)
class TriageModePolicy:
    """Explicit behavioral policy flags for a triage mode."""
    name: TriageModeName
    description: str
    presume_regression_on_unexplained_relaxation: bool
    strict_document_scrutiny: bool
    allow_commit_alone_for_intended: bool = False  # NEVER True in any mode!


MODE_POLICIES: dict[TriageModeName, TriageModePolicy] = {
    "default": TriageModePolicy(
        name="default",
        description="Standard balanced evaluation. Uncorroborated or borderline changes yield UNCERTAIN.",
        presume_regression_on_unexplained_relaxation=False,
        strict_document_scrutiny=False,
    ),
    "strict": TriageModePolicy(
        name="strict",
        description="High burden of proof. Documentary-only intent is strictly UNCERTAIN; unexplained changes remain UNCERTAIN.",
        presume_regression_on_unexplained_relaxation=False,
        strict_document_scrutiny=True,
    ),
    "lenient": TriageModePolicy(
        name="lenient",
        description="Defensive security posture. A verified relaxation with zero intent evidence is classified as REGRESSION (R5l).",
        presume_regression_on_unexplained_relaxation=True,
        strict_document_scrutiny=False,
    ),
}


def get_mode_policy(mode_name: str) -> TriageModePolicy:
    """Returns the immutable policy configuration for the specified mode name."""
    m = mode_name.lower().strip()
    if m not in MODE_POLICIES:
        return MODE_POLICIES["default"]
    return MODE_POLICIES[m]  # type: ignore[index]
