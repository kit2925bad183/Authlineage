"""Unit tests for Regression Localization Engine (Phase 7 §2.5)."""
import pytest

from authlineage.localization import (
    BisectionLocalizationStrategy,
    InvalidSequenceError,
    LocalizationInput,
    LocalizationResult,
    ReferenceConditionError,
    ReleaseObservation,
    ReleaseSequence,
    localize_regression,
)


def _make_obs(release_id: str, state: str, buildable: bool = True, build_error: str = None) -> ReleaseObservation:
    return ReleaseObservation(
        observation_id=f"obs_{release_id}",
        release_id=release_id,
        state=state,
        buildable=buildable,
        build_error=build_error,
        oracle_verdict="DENIAL" if state == "DENIED" else ("DATA_LEAK" if state == "ALLOWED" else None),
    )


def test_simple_regression_at_fourth_release():
    # R1: ALLOWED, R2: DENIED, R3: DENIED, R4: ALLOWED, R5: ALLOWED -> R4
    releases = ["R1", "R2", "R3", "R4", "R5"]
    observations = {
        "R1": _make_obs("R1", "ALLOWED"),
        "R2": _make_obs("R2", "DENIED"),
        "R3": _make_obs("R3", "DENIED"),
        "R4": _make_obs("R4", "ALLOWED"),
        "R5": _make_obs("R5", "ALLOWED"),
    }
    inp = LocalizationInput(
        project_id="proj_loc_1",
        ordered_release_ids=releases,
        reference_vulnerable_id="R1",
        reference_fixed_id="R2",
        observations=observations,
    )
    result = localize_regression(inp)
    assert result.outcome == "LOCALIZED"
    assert result.first_affected_release == "R4"
    assert result.previous_unaffected_release == "R3"
    assert result.lower_bound == "R3"
    assert result.upper_bound == "R4"


def test_regression_at_final_release():
    # R1: ALLOWED, R2: DENIED, R3: DENIED, R4: DENIED, R5: ALLOWED -> R5
    releases = ["R1", "R2", "R3", "R4", "R5"]
    observations = {
        "R1": _make_obs("R1", "ALLOWED"),
        "R2": _make_obs("R2", "DENIED"),
        "R3": _make_obs("R3", "DENIED"),
        "R4": _make_obs("R4", "DENIED"),
        "R5": _make_obs("R5", "ALLOWED"),
    }
    inp = LocalizationInput(
        project_id="proj_loc_2",
        ordered_release_ids=releases,
        reference_vulnerable_id="R1",
        reference_fixed_id="R2",
        observations=observations,
    )
    result = localize_regression(inp)
    assert result.outcome == "LOCALIZED"
    assert result.first_affected_release == "R5"
    assert result.previous_unaffected_release == "R4"


def test_multiple_regressions_finds_earliest():
    # R1: ALLOWED, R2: DENIED, R3: ALLOWED (reg 1), R4: DENIED (fix 2), R5: ALLOWED (reg 2)
    releases = ["R1", "R2", "R3", "R4", "R5"]
    observations = {
        "R1": _make_obs("R1", "ALLOWED"),
        "R2": _make_obs("R2", "DENIED"),
        "R3": _make_obs("R3", "ALLOWED"),
        "R4": _make_obs("R4", "DENIED"),
        "R5": _make_obs("R5", "ALLOWED"),
    }
    inp = LocalizationInput(
        project_id="proj_loc_3",
        ordered_release_ids=releases,
        reference_fixed_id="R2",
        observations=observations,
    )
    result = localize_regression(inp)
    assert result.outcome == "LOCALIZED"
    assert result.first_affected_release == "R3"
    assert result.previous_unaffected_release == "R2"


def test_no_observed_regression():
    # R1: ALLOWED, R2: DENIED, R3: DENIED, R4: DENIED, R5: DENIED
    releases = ["R1", "R2", "R3", "R4", "R5"]
    observations = {
        "R1": _make_obs("R1", "ALLOWED"),
        "R2": _make_obs("R2", "DENIED"),
        "R3": _make_obs("R3", "DENIED"),
        "R4": _make_obs("R4", "DENIED"),
        "R5": _make_obs("R5", "DENIED"),
    }
    inp = LocalizationInput(
        project_id="proj_loc_4",
        ordered_release_ids=releases,
        reference_fixed_id="R2",
        observations=observations,
    )
    result = localize_regression(inp)
    assert result.outcome == "NO_REGRESSION_OBSERVED"
    assert result.first_affected_release is None
    assert result.previous_unaffected_release == "R5"


def test_unbuildable_release_across_transition_yields_ambiguous_range():
    # R1: ALLOWED, R2: DENIED, R3: UNBUILDABLE, R4: ALLOWED
    # The regression could have occurred in R3 or R4!
    releases = ["R1", "R2", "R3", "R4"]
    observations = {
        "R1": _make_obs("R1", "ALLOWED"),
        "R2": _make_obs("R2", "DENIED"),
        "R3": _make_obs("R3", "UNBUILDABLE", buildable=False, build_error="Compilation error in module auth"),
        "R4": _make_obs("R4", "ALLOWED"),
    }
    inp = LocalizationInput(
        project_id="proj_loc_5",
        ordered_release_ids=releases,
        reference_fixed_id="R2",
        observations=observations,
    )
    result = localize_regression(inp)
    assert result.outcome == "AMBIGUOUS_RANGE"
    assert result.first_affected_release is None
    assert result.lower_bound == "R2"
    assert result.upper_bound == "R4"
    assert "R3" in result.build_failures


def test_oracle_inconclusive_result_yields_insufficient():
    # R1: ALLOWED, R2: INCONCLUSIVE, R3: ALLOWED
    releases = ["R1", "R2", "R3"]
    observations = {
        "R1": _make_obs("R1", "ALLOWED"),
        "R2": _make_obs("R2", "INCONCLUSIVE"),
        "R3": _make_obs("R3", "ALLOWED"),
    }
    inp = LocalizationInput(
        project_id="proj_loc_6",
        ordered_release_ids=releases,
        reference_fixed_id="R2",
        observations=observations,
    )
    result = localize_regression(inp)
    assert result.outcome == "INSUFFICIENT"


def test_invalid_sequence_empty_or_single():
    with pytest.raises(InvalidSequenceError):
        ReleaseSequence.from_ids([])

    with pytest.raises(InvalidSequenceError):
        localize_regression(
            LocalizationInput(
                project_id="p1",
                ordered_release_ids=["R1"],
                observations={"R1": _make_obs("R1", "DENIED")},
            )
        )


def test_invalid_reference_ordering():
    # Reference vulnerable must precede reference fixed
    releases = ["R1", "R2", "R3"]
    observations = {
        "R1": _make_obs("R1", "DENIED"),
        "R2": _make_obs("R2", "ALLOWED"),
        "R3": _make_obs("R3", "ALLOWED"),
    }
    with pytest.raises(ReferenceConditionError):
        localize_regression(
            LocalizationInput(
                project_id="p2",
                ordered_release_ids=releases,
                reference_vulnerable_id="R3",  # vulnerable after fixed
                reference_fixed_id="R1",
                observations=observations,
            )
        )


def test_reference_fixed_must_be_observed_denied():
    releases = ["R1", "R2", "R3"]
    observations = {
        "R1": _make_obs("R1", "ALLOWED"),
        "R2": _make_obs("R2", "ALLOWED"),  # fixed cannot be observed ALLOWED
        "R3": _make_obs("R3", "ALLOWED"),
    }
    with pytest.raises(ReferenceConditionError):
        localize_regression(
            LocalizationInput(
                project_id="p3",
                ordered_release_ids=releases,
                reference_vulnerable_id="R1",
                reference_fixed_id="R2",
                observations=observations,
            )
        )


def test_deterministic_repeated_execution():
    releases = ["R1", "R2", "R3", "R4", "R5"]
    observations = {
        "R1": _make_obs("R1", "ALLOWED"),
        "R2": _make_obs("R2", "DENIED"),
        "R3": _make_obs("R3", "DENIED"),
        "R4": _make_obs("R4", "ALLOWED"),
        "R5": _make_obs("R5", "ALLOWED"),
    }
    inp1 = LocalizationInput(
        project_id="proj_loc_det",
        ordered_release_ids=releases,
        reference_fixed_id="R2",
        observations=observations,
    )
    inp2 = LocalizationInput(
        project_id="proj_loc_det",
        ordered_release_ids=releases,
        reference_fixed_id="R2",
        observations=observations,
    )
    r1 = localize_regression(inp1)
    r2 = localize_regression(inp2)
    assert r1.input_fingerprint == r2.input_fingerprint
    assert r1.result_fingerprint == r2.result_fingerprint
    assert r1.outcome == r2.outcome == "LOCALIZED"
    assert r1.first_affected_release == r2.first_affected_release == "R4"
