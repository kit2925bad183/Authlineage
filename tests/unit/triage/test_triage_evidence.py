"""Unit tests for AuthLineage Phase 6 Evidence processing, deduplication, and source counting."""

import pytest
from authlineage.triage.models import EvidenceItem, TriageInput, TriageResult
from authlineage.triage.evidence import (
    deduplicate_evidence,
    count_independent_doc_sources,
    group_evidence,
    legacy_evidence_to_items,
)
from authlineage.triage.triage import Evidence


def test_evidence_item_creation_and_hash():
    item = EvidenceItem(
        evidence_id="ev_001",
        evidence_type="test_asserts_new_access",
        source_file="tests/test_auth.py",
        description="Explicit test asserting public access",
        confidence=1.0,
        verified=True,
    )
    assert item.evidence_id == "ev_001"
    assert item.evidence_type == "test_asserts_new_access"
    assert item.polarity == "intent"
    assert item.strength == "strong"
    assert item.compute_content_hash() != ""
    assert len(item.compute_content_hash()) == 64


def test_deduplicate_evidence_removes_exact_duplicates():
    item1 = EvidenceItem(
        evidence_id="ev_1",
        evidence_type="commit_msg",
        source_commit="commit:abc1234",
        description="Allow public read",
    )
    # Identical content, different ID
    item2 = EvidenceItem(
        evidence_id="ev_2",
        evidence_type="commit_msg",
        source_commit="commit:abc1234",
        description="Allow public read",
    )
    # Distinct item
    item3 = EvidenceItem(
        evidence_id="ev_3",
        evidence_type="release_note",
        source_file="docs/RELEASE_NOTES.md",
        description="Public access documented",
    )

    deduped = deduplicate_evidence([item1, item2, item3])
    assert len(deduped) == 2
    assert deduped[0].evidence_id == "ev_1"
    assert deduped[1].evidence_id == "ev_3"


def test_count_independent_doc_sources_collates_release_notes_and_changelog():
    # Both release note and changelog referring to same change count as ONE doc source
    item_rel_notes = EvidenceItem(
        evidence_id="doc_1",
        evidence_type="release_note",
        source_file="RELEASE_NOTES.md",
        description="v2.0 allows anonymous read access to endpoints",
    )
    item_changelog = EvidenceItem(
        evidence_id="doc_2",
        evidence_type="changelog",
        source_file="CHANGELOG.md",
        description="v2.0 allows anonymous read access to endpoints",
    )

    count = count_independent_doc_sources([item_rel_notes, item_changelog])
    # Single-source collation rule: changelog + release note count as 1 source
    assert count == 1


def test_count_independent_doc_sources_zero_when_no_docs():
    item_test = EvidenceItem(
        evidence_id="test_1",
        evidence_type="test_asserts_new_access",
        source_file="tests/test_api.py",
        description="Test asserting public access",
    )
    assert count_independent_doc_sources([item_test]) == 0


def test_group_evidence_categorizes_correctly():
    anti_intent = EvidenceItem(
        evidence_id="anti_1",
        evidence_type="fix_hunk_removed",
        source_commit="commit:987654",
        description="Security check was deleted",
    )
    test_ev = EvidenceItem(
        evidence_id="test_1",
        evidence_type="test_asserts_new_access",
        source_file="tests/test_api.py",
        description="Unit test verifying public access",
    )
    doc_ev = EvidenceItem(
        evidence_id="doc_1",
        evidence_type="release_note",
        source_file="RELEASE_NOTES.md",
        description="Public API release notes",
    )
    commit_ev = EvidenceItem(
        evidence_id="commit_1",
        evidence_type="commit_msg",
        source_commit="commit:123456",
        description="Commit message",
    )

    grouped = group_evidence([anti_intent, test_ev, doc_ev, commit_ev])
    assert len(grouped["anti_intent"]) == 1
    assert len(grouped["executable_test"]) == 1
    assert len(grouped["documentation"]) == 1
    assert len(grouped["commit"]) == 1


def test_legacy_evidence_to_items():
    legacy = Evidence(
        mapping_outcome="MATCHED",
        fix_hunk_removed=True,
        relaxation_localized=False,
        later_fix_restored=False,
        test_asserts_new_access=False,
        release_note_intent=True,
        changelog_intent=True,
        commit_msg_intent=True,
    )

    items = legacy_evidence_to_items(legacy)
    assert len(items) == 4
    types = [item.evidence_type for item in items]
    assert "fix_hunk_removed" in types
    assert "release_note" in types
    assert "changelog" in types
    assert "commit_msg" in types


def test_triage_input_deterministic_fingerprint():
    inp1 = TriageInput(
        mapping_outcome="MATCHED",
        relaxed=True,
        legit_control_ok=True,
        observation_stable=True,
        mode="default",
        evidence_items=[
            EvidenceItem(
                evidence_id="ev_a",
                evidence_type="test_asserts_new_access",
                source_file="tests/test.py",
                description="Test 1",
            ),
            EvidenceItem(
                evidence_id="ev_b",
                evidence_type="release_note",
                source_file="notes.md",
                description="Release note 1",
            ),
        ],
    )
    inp2 = TriageInput(
        mapping_outcome="MATCHED",
        relaxed=True,
        legit_control_ok=True,
        observation_stable=True,
        mode="default",
        evidence_items=[
            # Reversed list order
            EvidenceItem(
                evidence_id="ev_b",
                evidence_type="release_note",
                source_file="notes.md",
                description="Release note 1",
            ),
            EvidenceItem(
                evidence_id="ev_a",
                evidence_type="test_asserts_new_access",
                source_file="tests/test.py",
                description="Test 1",
            ),
        ],
    )
    assert inp1.compute_fingerprint() == inp2.compute_fingerprint()
