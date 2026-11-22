"""Unit tests for PET-CLASSIFY (M6): every decision rule and the key edge cases."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from authlineage.triage.triage import Evidence, classify


def ev(**kw):
    base = dict(mapping_outcome="MATCHED", relaxed=True)
    base.update(kw)
    return Evidence(**base)


def test_insufficient_on_abstain():
    assert classify(ev(mapping_outcome="ABSTAIN")).label == "INSUFFICIENT"


def test_operation_not_found():
    assert classify(ev(mapping_outcome="NOT_FOUND_VERIFIED")).label == "OPERATION_NOT_FOUND"


def test_insufficient_on_failed_control():
    assert classify(ev(legit_control_ok=False)).label == "INSUFFICIENT"


def test_no_relaxation():
    assert classify(ev(relaxed=False)).label == "NO_RELAXATION"


def test_regression_on_fix_hunk_removed():
    r = classify(ev(fix_hunk_removed=True))
    assert r.label == "REGRESSION" and r.rule_id == "R2"


def test_regression_on_localized_relaxation():
    assert classify(ev(relaxation_localized=True)).label == "REGRESSION"


def test_intended_needs_test_plus_doc():
    r = classify(ev(test_asserts_new_access=True, changelog_intent=True))
    assert r.label == "INTENDED" and r.rule_id == "R3"


def test_commit_message_alone_never_intended():
    r = classify(ev(commit_msg_intent=True))
    assert r.label != "INTENDED"


def test_contradiction_is_uncertain():
    r = classify(ev(fix_hunk_removed=True, test_asserts_new_access=True, changelog_intent=True))
    assert r.label == "UNCERTAIN" and r.rule_id == "R1"


def test_single_doc_source_uncertain_default():
    assert classify(ev(changelog_intent=True)).label == "UNCERTAIN"


def test_lenient_flags_bare_relaxation():
    assert classify(ev(), strictness="lenient").label == "REGRESSION"
    assert classify(ev()).label == "UNCERTAIN"


def test_strict_downgrades_doc_only_intent():
    assert classify(ev(changelog_intent=True), strictness="strict").rule_id == "R4s"
