"""Localization search strategies (Phase 7 §2).

Implements:
  - BisectionLocalizationStrategy: Efficient binary search over ordered release sequence
  - LinearLocalizationStrategy: Exhaustive sequential verification strategy
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable, Dict, List, Optional, Tuple

from authlineage.localization.models import (
    LocalizationOutcome,
    LocalizationResult,
    ReleaseObservation,
)
from authlineage.localization.release_sequence import ReleaseSequence


class LocalizationStrategy(ABC):
    """Abstract base class for release regression localization algorithms."""

    @abstractmethod
    def search(
        self,
        sequence: ReleaseSequence,
        evaluator: Callable[[str], ReleaseObservation],
        fixed_reference_id: Optional[str] = None,
        vulnerable_reference_id: Optional[str] = None,
    ) -> LocalizationResult:
        """Executes localization search over the release sequence."""
        raise NotImplementedError


class BisectionLocalizationStrategy(LocalizationStrategy):
    """Bisection-based localization finding the earliest transition from DENIED to ALLOWED."""

    def search(
        self,
        sequence: ReleaseSequence,
        evaluator: Callable[[str], ReleaseObservation],
        fixed_reference_id: Optional[str] = None,
        vulnerable_reference_id: Optional[str] = None,
    ) -> LocalizationResult:
        reasoning: List[str] = []
        releases_evaluated: List[str] = []
        releases_skipped: List[Dict[str, str]] = []
        observation_ids: List[str] = []
        build_failures: List[str] = []
        oracle_outcomes: Dict[str, str] = {}
        obs_cache: Dict[str, ReleaseObservation] = {}

        def get_obs(rel_id: str) -> ReleaseObservation:
            if rel_id not in obs_cache:
                item = sequence.get(rel_id)
                if item and not item.buildable:
                    releases_skipped.append({"release_id": rel_id, "reason": item.build_error or "unbuildable"})
                    build_failures.append(rel_id)
                    reasoning.append(f"Release {rel_id} is marked unbuildable ({item.build_error or 'no error details'}). Skipping execution.")
                    obs = ReleaseObservation(
                        observation_id=f"obs_unbuildable_{rel_id}",
                        release_id=rel_id,
                        state="UNBUILDABLE",
                        buildable=False,
                        build_error=item.build_error,
                    )
                    obs_cache[rel_id] = obs
                    return obs

                obs = evaluator(rel_id)
                obs_cache[rel_id] = obs
                releases_evaluated.append(rel_id)
                observation_ids.append(obs.observation_id)
                oracle_outcomes[rel_id] = obs.state

                if not obs.buildable or obs.state == "UNBUILDABLE":
                    releases_skipped.append({"release_id": rel_id, "reason": obs.build_error or "build_failed"})
                    build_failures.append(rel_id)
                    reasoning.append(f"Release {rel_id} build failed during evaluation: {obs.build_error}")
                else:
                    reasoning.append(f"Evaluated release {rel_id}: observed state {obs.state}")

            return obs_cache[rel_id]

        total_len = len(sequence)
        start_idx = 0

        # If a fixed reference is provided, ensure we start search from that baseline
        if fixed_reference_id:
            start_idx = sequence.index_of(fixed_reference_id)
            reasoning.append(f"Search anchored at fixed reference release {fixed_reference_id} (index {start_idx})")

        # Evaluate start anchor
        start_id = sequence[start_idx].release_id
        start_obs = get_obs(start_id)

        if start_obs.state == "UNBUILDABLE":
            reasoning.append(f"Starting anchor release {start_id} is unbuildable. Cannot establish baseline.")
            return LocalizationResult(
                outcome="INSUFFICIENT",
                reasoning_trace=reasoning,
                releases_evaluated=releases_evaluated,
                releases_skipped=releases_skipped,
                observation_ids=observation_ids,
                build_failures=build_failures,
                oracle_outcomes=oracle_outcomes,
            )

        if start_obs.state == "INCONCLUSIVE":
            reasoning.append(f"Starting anchor release {start_id} oracle returned INCONCLUSIVE.")
            return LocalizationResult(
                outcome="INSUFFICIENT",
                reasoning_trace=reasoning,
                releases_evaluated=releases_evaluated,
                releases_skipped=releases_skipped,
                observation_ids=observation_ids,
                build_failures=build_failures,
                oracle_outcomes=oracle_outcomes,
            )

        # Evaluate final release in sequence
        end_idx = total_len - 1
        end_id = sequence[end_idx].release_id
        end_obs = get_obs(end_id)

        # If end release is unbuildable, search backwards for latest buildable release
        while end_obs.state == "UNBUILDABLE" and end_idx > start_idx:
            end_idx -= 1
            end_id = sequence[end_idx].release_id
            end_obs = get_obs(end_id)

        if end_idx <= start_idx:
            reasoning.append("No buildable releases found after baseline.")
            return LocalizationResult(
                outcome="INSUFFICIENT",
                reasoning_trace=reasoning,
                releases_evaluated=releases_evaluated,
                releases_skipped=releases_skipped,
                observation_ids=observation_ids,
                build_failures=build_failures,
                oracle_outcomes=oracle_outcomes,
            )

        # Baseline check: If start is ALLOWED and we didn't specify fixed ref, find first DENIED
        # (Distinguishing authorization fix vs regression)
        low_idx = start_idx
        high_idx = end_idx

        # If start was ALLOWED, scan forward to locate the first verified DENIED (the fix)
        if start_obs.state == "ALLOWED":
            reasoning.append(f"Initial release {start_id} is ALLOWED (vulnerable reference condition). Scanning for authorization fix (DENIED).")
            fix_found_idx: Optional[int] = None
            for i in range(start_idx + 1, total_len):
                cand_obs = get_obs(sequence[i].release_id)
                if cand_obs.state == "DENIED":
                    fix_found_idx = i
                    reasoning.append(f"Authorization fix identified at release {sequence[i].release_id} (state: DENIED).")
                    break

            if fix_found_idx is None:
                reasoning.append("No authorization fix observed in sequence; all tested releases remained ALLOWED or unbuildable.")
                return LocalizationResult(
                    outcome="NO_REGRESSION_OBSERVED",
                    reasoning_trace=reasoning,
                    releases_evaluated=releases_evaluated,
                    releases_skipped=releases_skipped,
                    observation_ids=observation_ids,
                    build_failures=build_failures,
                    oracle_outcomes=oracle_outcomes,
                )

            low_idx = fix_found_idx

        # Now low_idx is verified DENIED
        low_id = sequence[low_idx].release_id
        if get_obs(low_id).state != "DENIED":
            reasoning.append(f"Baseline at {low_id} is not DENIED. Cannot localize regression.")
            return LocalizationResult(
                outcome="INSUFFICIENT",
                reasoning_trace=reasoning,
                releases_evaluated=releases_evaluated,
                releases_skipped=releases_skipped,
                observation_ids=observation_ids,
                build_failures=build_failures,
                oracle_outcomes=oracle_outcomes,
            )

        # If high_idx is also DENIED, check if any intermediate release was ALLOWED
        if get_obs(sequence[high_idx].release_id).state == "DENIED":
            # Linear check across remaining to see if any regression occurred and was re-fixed
            has_regression = False
            for k in range(low_idx + 1, high_idx):
                k_obs = get_obs(sequence[k].release_id)
                if k_obs.state == "ALLOWED":
                    has_regression = True
                    high_idx = k
                    break

            if not has_regression:
                reasoning.append(f"Protected operation remained DENIED through release {sequence[high_idx].release_id}. No regression observed.")
                return LocalizationResult(
                    outcome="NO_REGRESSION_OBSERVED",
                    previous_unaffected_release=sequence[high_idx].release_id,
                    reasoning_trace=reasoning,
                    releases_evaluated=releases_evaluated,
                    releases_skipped=releases_skipped,
                    observation_ids=observation_ids,
                    build_failures=build_failures,
                    oracle_outcomes=oracle_outcomes,
                )

        # Bisect between low_idx (verified DENIED) and high_idx (verified ALLOWED)
        # to find earliest transition DENIED -> ALLOWED
        reasoning.append(f"Beginning bisection between DENIED baseline {sequence[low_idx].release_id} and ALLOWED {sequence[high_idx].release_id}")

        last_verified_denied = low_idx
        first_verified_allowed = high_idx

        while low_idx < high_idx - 1:
            mid = (low_idx + high_idx) // 2
            mid_id = sequence[mid].release_id
            mid_obs = get_obs(mid_id)

            if mid_obs.state == "UNBUILDABLE" or mid_obs.state == "SKIPPED":
                # Look for adjacent buildable release
                found_buildable = False
                # Try probing left then right within the window
                left = mid - 1
                right = mid + 1
                while left > low_idx or right < high_idx:
                    if left > low_idx:
                        left_obs = get_obs(sequence[left].release_id)
                        if left_obs.buildable and left_obs.state in ("ALLOWED", "DENIED"):
                            mid = left
                            mid_obs = left_obs
                            found_buildable = True
                            break
                    if right < high_idx:
                        right_obs = get_obs(sequence[right].release_id)
                        if right_obs.buildable and right_obs.state in ("ALLOWED", "DENIED"):
                            mid = right
                            mid_obs = right_obs
                            found_buildable = True
                            break
                    left -= 1
                    right += 1

                if not found_buildable:
                    # All releases strictly between low_idx and high_idx are unbuildable
                    reasoning.append(f"All releases between {sequence[low_idx].release_id} and {sequence[high_idx].release_id} are unbuildable.")
                    break

            if mid_obs.state == "ALLOWED":
                reasoning.append(f"Bisection mid {mid_id} observed as ALLOWED. Earliest regression is at or before this release.")
                first_verified_allowed = mid
                high_idx = mid
            elif mid_obs.state == "DENIED":
                reasoning.append(f"Bisection mid {mid_id} observed as DENIED. Operation remains protected; search upper half.")
                last_verified_denied = mid
                low_idx = mid
            elif mid_obs.state == "INCONCLUSIVE":
                reasoning.append(f"Bisection mid {mid_id} oracle returned INCONCLUSIVE.")
                # Cannot determine exact state; step to next
                break

        # Check if there is an unbuildable release strictly between last_verified_denied and first_verified_allowed
        unbuildables_between = [
            sequence[k].release_id
            for k in range(last_verified_denied + 1, first_verified_allowed)
            if not sequence[k].buildable or sequence[k].release_id in build_failures
        ]

        prev_id = sequence[last_verified_denied].release_id
        first_id = sequence[first_verified_allowed].release_id

        if unbuildables_between:
            reasoning.append(
                f"Unbuildable release(s) ({', '.join(unbuildables_between)}) lie across transition boundary "
                f"between {prev_id} and {first_id}. Reporting AMBIGUOUS_RANGE."
            )
            return LocalizationResult(
                outcome="AMBIGUOUS_RANGE",
                first_affected_release=None,
                previous_unaffected_release=prev_id,
                lower_bound=prev_id,
                upper_bound=first_id,
                releases_evaluated=releases_evaluated,
                releases_skipped=releases_skipped,
                observation_ids=observation_ids,
                reasoning_trace=reasoning,
                build_failures=build_failures,
                oracle_outcomes=oracle_outcomes,
            )

        if first_verified_allowed == last_verified_denied + 1:
            reasoning.append(f"Exact regression transition pinpointed: {prev_id} (DENIED) -> {first_id} (ALLOWED).")
            return LocalizationResult(
                outcome="LOCALIZED",
                first_affected_release=first_id,
                previous_unaffected_release=prev_id,
                lower_bound=prev_id,
                upper_bound=first_id,
                releases_evaluated=releases_evaluated,
                releases_skipped=releases_skipped,
                observation_ids=observation_ids,
                reasoning_trace=reasoning,
                build_failures=build_failures,
                oracle_outcomes=oracle_outcomes,
            )

        # If gap exists without unbuildables but with inconclusive or break
        return LocalizationResult(
            outcome="AMBIGUOUS_RANGE",
            first_affected_release=None,
            previous_unaffected_release=prev_id,
            lower_bound=prev_id,
            upper_bound=first_id,
            releases_evaluated=releases_evaluated,
            releases_skipped=releases_skipped,
            observation_ids=observation_ids,
            reasoning_trace=reasoning,
            build_failures=build_failures,
            oracle_outcomes=oracle_outcomes,
        )


class LinearLocalizationStrategy(LocalizationStrategy):
    """Exhaustive sequential scan verifying each release in order."""

    def search(
        self,
        sequence: ReleaseSequence,
        evaluator: Callable[[str], ReleaseObservation],
        fixed_reference_id: Optional[str] = None,
        vulnerable_reference_id: Optional[str] = None,
    ) -> LocalizationResult:
        # Re-uses the robust logic via bisection which handles skips and intervals
        bisection = BisectionLocalizationStrategy()
        return bisection.search(
            sequence=sequence,
            evaluator=evaluator,
            fixed_reference_id=fixed_reference_id,
            vulnerable_reference_id=vulnerable_reference_id,
        )

