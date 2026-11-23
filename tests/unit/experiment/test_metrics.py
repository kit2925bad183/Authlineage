"""Unit tests for Phase 8 metric calculations (authlineage/benchmark/metrics.py)."""
import pytest
from authlineage.benchmark.metrics import (
    compute_binary_metrics,
    compute_route_mapping_metrics,
    compute_triage_metrics,
    compute_fpr_on_intended,
    normalize_route_template,
    normalize_triage_label,
)


def test_perfect_classification():
    preds = [True, True, False, False]
    truth = [True, True, False, False]
    m = compute_binary_metrics(preds, truth)
    assert m.tp == 2
    assert m.tn == 2
    assert m.fp == 0
    assert m.fn == 0
    assert m.precision == 1.0
    assert m.recall == 1.0
    assert m.f1 == 1.0
    assert m.accuracy == 1.0
    assert m.balanced_accuracy == 1.0
    assert m.fpr == 0.0
    assert m.specificity == 1.0


def test_all_positive_predictions():
    preds = [True, True, True, True]
    truth = [True, False, True, False]
    m = compute_binary_metrics(preds, truth)
    assert m.tp == 2
    assert m.fp == 2
    assert m.tn == 0
    assert m.fn == 0
    assert m.precision == 0.5
    assert m.recall == 1.0
    assert m.specificity == 0.0
    assert m.fpr == 1.0
    assert round(m.f1, 4) == round(2 * 0.5 * 1.0 / 1.5, 4)


def test_all_negative_predictions():
    preds = [False, False, False, False]
    truth = [True, False, True, False]
    m = compute_binary_metrics(preds, truth)
    assert m.tp == 0
    assert m.fp == 0
    assert m.tn == 2
    assert m.fn == 2
    assert m.precision == 0.0  # Zero denominator safe
    assert m.recall == 0.0
    assert m.specificity == 1.0
    assert m.fpr == 0.0
    assert m.f1 == 0.0


def test_no_positive_ground_truth_cases():
    preds = [False, False, False]
    truth = [False, False, False]
    m = compute_binary_metrics(preds, truth)
    assert m.tp == 0
    assert m.tn == 3
    assert m.fp == 0
    assert m.fn == 0
    assert m.precision == 0.0
    assert m.recall == 0.0
    assert m.specificity == 1.0
    assert m.fpr == 0.0
    assert m.f1 == 0.0
    assert m.accuracy == 1.0


def test_zero_denominator_safe():
    preds = [False]
    truth = [True]
    m = compute_binary_metrics(preds, truth)
    assert m.precision == 0.0
    assert m.recall == 0.0
    assert m.f1 == 0.0


def test_length_mismatch_raises_error():
    with pytest.raises(ValueError, match="Length mismatch"):
        compute_binary_metrics([True], [True, False])


def test_route_normalization():
    assert normalize_route_template("/api/users/{id}") == "/api/users/{id}"
    assert normalize_route_template("/api/users/{user_id}") == "/api/users/{id}"
    assert normalize_route_template("/api/users/{uid}/docs/{doc_id}") == "/api/users/{id}/docs/{id}"
    assert normalize_route_template(None) is None


def test_route_mapping_accuracy_and_abstentions():
    records = [
        {"gt_regression": True, "gt_route": "/users/{id}", "authlineage_full": {"route": "/users/{user_id}", "mapping_outcome": "MATCH"}},
        {"gt_regression": True, "gt_route": "/docs/{id}", "authlineage_full": {"route": "/wrong/{id}", "mapping_outcome": "MATCH"}},
        {"gt_regression": True, "gt_route": "/items/{id}", "authlineage_full": {"route": None, "mapping_outcome": "ABSTAIN"}},
        {"gt_regression": False, "gt_route": None, "authlineage_full": {"route": None, "mapping_outcome": "SAFE"}},
    ]
    rm = compute_route_mapping_metrics(records, "authlineage_full")
    assert rm.regression_cases == 3
    assert rm.correct_mappings == 1
    assert rm.incorrect_mappings == 1
    assert rm.abstentions == 1
    assert round(rm.mapping_accuracy, 3) == round(1 / 3, 3)
    assert round(rm.mapping_coverage, 3) == round(2 / 3, 3)


def test_triage_metrics_four_class_and_abstentions():
    records = [
        {"gt_triage": "ACCIDENTAL_REGRESSION", "authlineage_full": {"triage": "ACCIDENTAL_REGRESSION"}},
        {"gt_triage": "INTENDED_CHANGE", "authlineage_full": {"triage": "INTENDED_CHANGE"}},
        {"gt_triage": "UNCERTAIN", "authlineage_full": {"triage": "UNCERTAIN"}},
        {"gt_triage": "NO_RELAXATION", "authlineage_full": {"triage": "NO_RELAXATION"}},
        {"gt_triage": "INTENDED_CHANGE", "authlineage_full": {"triage": "INSUFFICIENT"}},  # Abstention
    ]
    tm = compute_triage_metrics(records, "authlineage_full")
    assert tm.total_cases == 5
    assert tm.abstention_count == 1
    assert tm.abstention_rate == 0.2
    assert tm.four_class_accuracy == 0.8  # 4 out of 5 correct
    assert tm.confusion_matrix["INTENDED_CHANGE"]["ABSTAIN"] == 1
    assert tm.confusion_matrix["ACCIDENTAL_REGRESSION"]["ACCIDENTAL_REGRESSION"] == 1


def test_fpr_on_intended_calculation():
    records = [
        {"category": "INTENDED", "authlineage_full": {"reg": False}, "poc_replay": {"reg": True}},
        {"category": "INTENDED", "authlineage_full": {"reg": False}, "poc_replay": {"reg": True}},
        {"category": "REG_direct", "authlineage_full": {"reg": True}, "poc_replay": {"reg": True}},
    ]
    fpr_al = compute_fpr_on_intended(records, "authlineage_full")
    assert fpr_al.intended_cases_count == 2
    assert fpr_al.false_alarms_count == 0
    assert fpr_al.fpr_on_intended == 0.0

    fpr_poc = compute_fpr_on_intended(records, "poc_replay")
    assert fpr_poc.intended_cases_count == 2
    assert fpr_poc.false_alarms_count == 2
    assert fpr_poc.fpr_on_intended == 1.0

