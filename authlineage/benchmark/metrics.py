"""Comprehensive, reproducible metric calculations for AuthLineage evaluations (Phase 8).

Defines:
  1. Binary regression detection metrics (Precision, Recall, Specificity, FPR, F1, Accuracy, Balanced Accuracy)
  2. Route-mapping metrics (Exact match, correct/incorrect, abstentions, coverage)
  3. Policy triage metrics (4-class accuracy, per-class precision/recall, macro F1, confusion matrix, abstention rate)
  4. False-positive rate on intended policy changes (safety metric)
  5. Operational metrics (Probes consumed, runtime, oracle inconclusive rate)

Design Rules:
  - Zero-denominator behavior is documented and safe (returns 0.0, avoiding division by zero or NaN propagation).
  - Abstentions (such as INSUFFICIENT) are treated as abstentions, never counted as correct classifications.
  - No method receives ground-truth labels.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class BinaryClassificationMetrics:
    tp: int
    fp: int
    fn: int
    tn: int
    total: int
    precision: float
    recall: float
    specificity: float
    fpr: float
    f1: float
    accuracy: float
    balanced_accuracy: float
    f1_ci95: Tuple[float, float] = (0.0, 0.0)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tp": self.tp,
            "fp": self.fp,
            "fn": self.fn,
            "tn": self.tn,
            "total": self.total,
            "precision": round(self.precision, 4),
            "recall": round(self.recall, 4),
            "specificity": round(self.specificity, 4),
            "fpr": round(self.fpr, 4),
            "f1": round(self.f1, 4),
            "accuracy": round(self.accuracy, 4),
            "balanced_accuracy": round(self.balanced_accuracy, 4),
            "f1_ci95": [round(self.f1_ci95[0], 4), round(self.f1_ci95[1], 4)],
        }


def compute_binary_metrics(
    predictions: List[bool],
    ground_truth: List[bool],
    f1_ci95: Tuple[float, float] = (0.0, 0.0),
) -> BinaryClassificationMetrics:
    """Calculates binary classification metrics with safe zero-denominator rules.

    Positive Class: True (Regression)
    Negative Class: False (No Regression / Intended / Unchanged)
    """
    if len(predictions) != len(ground_truth):
        raise ValueError(
            f"Length mismatch: {len(predictions)} predictions vs {len(ground_truth)} ground-truth labels."
        )

    tp = sum(1 for p, t in zip(predictions, ground_truth) if p is True and t is True)
    fp = sum(1 for p, t in zip(predictions, ground_truth) if p is True and t is False)
    fn = sum(1 for p, t in zip(predictions, ground_truth) if p is False and t is True)
    tn = sum(1 for p, t in zip(predictions, ground_truth) if p is False and t is False)
    total = len(predictions)

    # Precision = TP / (TP + FP)
    precision = (tp / (tp + fp)) if (tp + fp) > 0 else 0.0

    # Recall = TP / (TP + FN)
    recall = (tp / (tp + fn)) if (tp + fn) > 0 else 0.0

    # Specificity = TN / (TN + FP)
    specificity = (tn / (tn + fp)) if (tn + fp) > 0 else 0.0

    # False Positive Rate = FP / (FP + TN)
    fpr = (fp / (fp + tn)) if (fp + tn) > 0 else 0.0

    # F1 Score = 2 * P * R / (P + R)
    f1 = (2.0 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    # Overall Accuracy
    accuracy = ((tp + tn) / total) if total > 0 else 0.0

    # Balanced Accuracy = (Recall + Specificity) / 2
    balanced_accuracy = 0.5 * (recall + specificity)

    return BinaryClassificationMetrics(
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        total=total,
        precision=precision,
        recall=recall,
        specificity=specificity,
        fpr=fpr,
        f1=f1,
        accuracy=accuracy,
        balanced_accuracy=balanced_accuracy,
        f1_ci95=f1_ci95,
    )


@dataclass
class RouteMappingMetrics:
    total_evaluated: int
    regression_cases: int
    correct_mappings: int
    incorrect_mappings: int
    abstentions: int
    mapping_accuracy: float
    mapping_coverage: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_evaluated": self.total_evaluated,
            "regression_cases": self.regression_cases,
            "correct_mappings": self.correct_mappings,
            "incorrect_mappings": self.incorrect_mappings,
            "abstentions": self.abstentions,
            "mapping_accuracy": round(self.mapping_accuracy, 4),
            "mapping_coverage": round(self.mapping_coverage, 4),
        }


def normalize_route_template(route: Optional[str]) -> Optional[str]:
    """Normalizes parameter placeholders like {id}, {user_id}, {param} into {id}."""
    if not route:
        return None
    return re.sub(r"\{[^}]+\}", "{id}", route).strip()


def compute_route_mapping_metrics(
    records: List[Dict[str, Any]],
    method_name: str = "authlineage_full",
) -> RouteMappingMetrics:
    """Computes exact route mapping accuracy on ground-truth regression cases."""
    reg_cases = [r for r in records if r.get("gt_regression") is True]
    if not reg_cases:
        return RouteMappingMetrics(
            total_evaluated=len(records),
            regression_cases=0,
            correct_mappings=0,
            incorrect_mappings=0,
            abstentions=0,
            mapping_accuracy=0.0,
            mapping_coverage=0.0,
        )

    correct = 0
    incorrect = 0
    abstained = 0

    for r in reg_cases:
        method_res = r.get(method_name, {})
        pred_route = normalize_route_template(method_res.get("route"))
        gt_route = normalize_route_template(r.get("gt_route"))

        if not pred_route or method_res.get("mapping_outcome") in ("NO_EQUIVALENT_ROUTE", "ABSTAIN"):
            abstained += 1
        elif pred_route == gt_route:
            correct += 1
        else:
            incorrect += 1

    total_reg = len(reg_cases)
    accuracy = (correct / total_reg) if total_reg > 0 else 0.0
    coverage = ((correct + incorrect) / total_reg) if total_reg > 0 else 0.0

    return RouteMappingMetrics(
        total_evaluated=len(records),
        regression_cases=total_reg,
        correct_mappings=correct,
        incorrect_mappings=incorrect,
        abstentions=abstained,
        mapping_accuracy=accuracy,
        mapping_coverage=coverage,
    )


# Standard 4-Class Triage Mapping
TRIAGE_CLASSES = ["ACCIDENTAL_REGRESSION", "INTENDED_CHANGE", "UNCERTAIN", "NO_RELAXATION"]

TRIAGE_ALIAS_MAP = {
    "REGRESSION": "ACCIDENTAL_REGRESSION",
    "ACCIDENTAL_REGRESSION": "ACCIDENTAL_REGRESSION",
    "INTENDED": "INTENDED_CHANGE",
    "INTENDED_CHANGE": "INTENDED_CHANGE",
    "UNCERTAIN": "UNCERTAIN",
    "NO_RELAXATION": "NO_RELAXATION",
    "SAFE": "NO_RELAXATION",
}


def normalize_triage_label(label: Optional[str]) -> Optional[str]:
    if not label:
        return None
    return TRIAGE_ALIAS_MAP.get(label.strip().upper(), label.strip().upper())


@dataclass
class TriageMetrics:
    total_cases: int
    four_class_accuracy: float
    macro_f1: float
    per_class: Dict[str, Dict[str, float]]
    confusion_matrix: Dict[str, Dict[str, int]]
    abstention_count: int
    abstention_rate: float
    triage_coverage: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_cases": self.total_cases,
            "four_class_accuracy": round(self.four_class_accuracy, 4),
            "macro_f1": round(self.macro_f1, 4),
            "per_class": self.per_class,
            "confusion_matrix": self.confusion_matrix,
            "abstention_count": self.abstention_count,
            "abstention_rate": round(self.abstention_rate, 4),
            "triage_coverage": round(self.triage_coverage, 4),
        }


def compute_triage_metrics(
    records: List[Dict[str, Any]],
    method_name: str = "authlineage_full",
) -> TriageMetrics:
    """Computes 4-class policy evolution triage metrics, macro F1, and confusion matrix.

    Treats INSUFFICIENT as an explicit abstention, never as a correct prediction.
    """
    total = len(records)
    if total == 0:
        return TriageMetrics(
            total_cases=0,
            four_class_accuracy=0.0,
            macro_f1=0.0,
            per_class={},
            confusion_matrix={},
            abstention_count=0,
            abstention_rate=0.0,
            triage_coverage=0.0,
        )

    # Initialize confusion matrix for the 4 canonical classes + ABSTAIN
    all_classes = list(TRIAGE_CLASSES)
    conf_mat: Dict[str, Dict[str, int]] = {gt: {pred: 0 for pred in all_classes + ["ABSTAIN"]} for gt in all_classes}

    correct_4class = 0
    abstentions = 0

    for r in records:
        gt_raw = r.get("gt_triage")
        gt = normalize_triage_label(gt_raw)
        if gt not in conf_mat:
            continue

        method_data = r.get(method_name, {})
        pred_raw = method_data.get("triage")
        pred = normalize_triage_label(pred_raw)

        if not pred or pred in ("INSUFFICIENT", "ABSTAIN", "NONE"):
            conf_mat[gt]["ABSTAIN"] += 1
            abstentions += 1
        elif pred in conf_mat[gt]:
            conf_mat[gt][pred] += 1
            if pred == gt:
                correct_4class += 1
        else:
            conf_mat[gt]["ABSTAIN"] += 1
            abstentions += 1

    four_class_acc = (correct_4class / total) if total > 0 else 0.0
    abstention_rate = (abstentions / total) if total > 0 else 0.0
    coverage = ((total - abstentions) / total) if total > 0 else 0.0

    # Compute per-class precision, recall, and F1
    per_class: Dict[str, Dict[str, float]] = {}
    f1_list = []

    for c in all_classes:
        tp = conf_mat[c][c]
        fp = sum(conf_mat[other][c] for other in all_classes if other != c)
        fn = sum(conf_mat[c][other] for other in all_classes + ["ABSTAIN"] if other != c)

        prec = (tp / (tp + fp)) if (tp + fp) > 0 else 0.0
        rec = (tp / (tp + fn)) if (tp + fn) > 0 else 0.0
        f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

        per_class[c] = {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
        }
        f1_list.append(f1)

    macro_f1 = (sum(f1_list) / len(f1_list)) if f1_list else 0.0

    return TriageMetrics(
        total_cases=total,
        four_class_accuracy=four_class_acc,
        macro_f1=macro_f1,
        per_class=per_class,
        confusion_matrix=conf_mat,
        abstention_count=abstentions,
        abstention_rate=abstention_rate,
        triage_coverage=coverage,
    )


@dataclass
class IntendedChangeFPR:
    intended_cases_count: int
    false_alarms_count: int
    fpr_on_intended: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "intended_cases_count": self.intended_cases_count,
            "false_alarms_count": self.false_alarms_count,
            "fpr_on_intended": round(self.fpr_on_intended, 4),
        }


def compute_fpr_on_intended(
    records: List[Dict[str, Any]],
    method_name: str = "authlineage_full",
) -> IntendedChangeFPR:
    """Computes the false positive rate specifically on INTENDED authorization changes."""
    intended_records = [r for r in records if r.get("category") == "INTENDED"]
    count = len(intended_records)
    if count == 0:
        return IntendedChangeFPR(intended_cases_count=0, false_alarms_count=0, fpr_on_intended=0.0)

    false_alarms = sum(
        1 for r in intended_records
        if r.get(method_name, {}).get("reg") is True
    )

    return IntendedChangeFPR(
        intended_cases_count=count,
        false_alarms_count=false_alarms,
        fpr_on_intended=false_alarms / count,
    )

