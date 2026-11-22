"""Main coordinator for Regression Localization (Phase 7 §2)."""
from __future__ import annotations

from typing import Callable, Optional
import uuid

from authlineage.localization.exceptions import (
    InsufficientObservationsError,
    InvalidSequenceError,
)
from authlineage.localization.models import (
    LocalizationInput,
    LocalizationResult,
    ReleaseObservation,
)
from authlineage.localization.release_sequence import ReleaseSequence
from authlineage.localization.strategies import (
    BisectionLocalizationStrategy,
    LinearLocalizationStrategy,
)
from authlineage.localization.validation import (
    validate_reference_conditions,
    validate_release_sequence,
)


def localize_regression(
    input_data: LocalizationInput,
    evaluator: Optional[Callable[[str], ReleaseObservation]] = None,
) -> LocalizationResult:
    """Executes regression localization across an ordered sequence of application releases.
    
    Args:
        input_data: Validated LocalizationInput specification.
        evaluator: Optional callable that receives a release_id and returns a ReleaseObservation.
                   If omitted, input_data.observations is used.
    
    Returns:
        LocalizationResult with outcome, boundaries, evaluated/skipped lists, and fingerprints.
    """
    input_fp = input_data.compute_fingerprint()

    # 1. Build and validate ReleaseSequence
    unbuildable_map = {}
    for rid, obs in input_data.observations.items():
        if not obs.buildable or obs.state == "UNBUILDABLE":
            unbuildable_map[rid] = obs.build_error or "build_failed"

    sequence = ReleaseSequence.from_ids(
        input_data.ordered_release_ids,
        unbuildable_map=unbuildable_map,
    )
    validate_release_sequence(sequence)

    # 2. Validate reference conditions
    validate_reference_conditions(
        sequence=sequence,
        reference_vulnerable_id=input_data.reference_vulnerable_id,
        reference_fixed_id=input_data.reference_fixed_id,
        observations=input_data.observations,
    )

    # 3. Resolve observation evaluator
    if evaluator is None:
        def default_evaluator(rel_id: str) -> ReleaseObservation:
            if rel_id in input_data.observations:
                return input_data.observations[rel_id]
            # Default fallback when observation is absent
            return ReleaseObservation(
                observation_id=f"obs_missing_{rel_id}",
                release_id=rel_id,
                state="INCONCLUSIVE",
                buildable=True,
                build_error="No observation provided for release",
            )
        active_evaluator = default_evaluator
    else:
        active_evaluator = evaluator

    # 4. Strategy selection
    strategy_name = (input_data.strategy or "bisection").lower()
    if strategy_name == "linear":
        strategy = LinearLocalizationStrategy()
    else:
        strategy = BisectionLocalizationStrategy()

    # 5. Execute search
    result = strategy.search(
        sequence=sequence,
        evaluator=active_evaluator,
        fixed_reference_id=input_data.reference_fixed_id,
        vulnerable_reference_id=input_data.reference_vulnerable_id,
    )

    result.input_fingerprint = input_fp
    result.algorithm_version = input_data.algorithm_version
    result.result_fingerprint = result.compute_result_fingerprint()

    return result


class _LegacyLocalizationResult:
    def __init__(self, first_bad: Optional[str], skipped: list, search_range: tuple, builds: int):
        self.first_bad = first_bad
        self.skipped = skipped
        self.search_range = search_range
        self.builds = builds


def localize(
    releases: list[str],
    verdict_fn: Callable[[str], Optional[bool]],
    good_ref: str,
    bad_ref: str,
) -> _LegacyLocalizationResult:
    """Backwards-compatible bisection helper for legacy unit test runners."""
    observations = {}
    skipped = []
    builds = 0

    for r in releases:
        v = verdict_fn(r)
        if v is None:
            # unbuildable
            skipped.append(r)
            observations[r] = ReleaseObservation(
                observation_id=f"obs_{r}",
                release_id=r,
                state="UNBUILDABLE",
                buildable=False,
                build_error="unbuildable",
            )
        elif v is True:
            observations[r] = ReleaseObservation(
                observation_id=f"obs_{r}",
                release_id=r,
                state="ALLOWED",
                buildable=True,
            )
        else:
            observations[r] = ReleaseObservation(
                observation_id=f"obs_{r}",
                release_id=r,
                state="DENIED",
                buildable=True,
            )

    inp = LocalizationInput(
        project_id="legacy",
        ordered_release_ids=releases,
        reference_fixed_id=good_ref if good_ref in releases else None,
        observations=observations,
    )

    # Count builds as non-reference evaluations
    res = localize_regression(inp)
    eval_count = max(0, len(res.releases_evaluated) - 2)

    lo = res.lower_bound or good_ref
    hi = res.upper_bound or bad_ref
    return _LegacyLocalizationResult(
        first_bad=res.first_affected_release,
        skipped=[s["release_id"] for s in res.releases_skipped],
        search_range=(lo, hi),
        builds=eval_count,
    )
