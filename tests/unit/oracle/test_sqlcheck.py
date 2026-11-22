"""Unit tests for the independent mutation and deletion verification subsystem (Phase 4 §D2).

Verifies that the secondary per-row verification path independently detects state
mutations and deletions, and tests agreement evaluation with the primary oracle.
"""
import pytest

from authlineage.oracle.sqlcheck import (
    IndependentCheckResult,
    agrees,
    independent_mutation_check,
)


class TestIndependentMutationCheck:
    """Tests the independent state verification comparison function."""

    def test_unchanged_document(self):
        """Identical document in before and after stores reports no mutation or deletion."""
        before = {"docs": {"doc-1": {"title": "Doc Alpha", "owner": "alice", "status": "draft"}}}
        after = {"docs": {"doc-1": {"title": "Doc Alpha", "owner": "alice", "status": "draft"}}}

        res = independent_mutation_check(before, after, target_id="doc-1")

        assert res["target_id"] == "doc-1"
        assert not res["mutated"]
        assert not res["deleted"]
        assert res["columns"] == []

    def test_mutated_single_column(self):
        """Modified field detected with affected column name."""
        before = {"docs": {"doc-1": {"title": "Old Title", "owner": "alice"}}}
        after = {"docs": {"doc-1": {"title": "New Title", "owner": "alice"}}}

        res = independent_mutation_check(before, after, target_id="doc-1")

        assert res["target_id"] == "doc-1"
        assert res["mutated"]
        assert not res["deleted"]
        assert res["columns"] == ["title"]

    def test_mutated_multiple_columns(self):
        """Multiple modified fields reported in sorted order."""
        before = {"docs": {"doc-1": {"title": "Old", "owner": "alice", "status": "active"}}}
        after = {"docs": {"doc-1": {"title": "New", "owner": "bob", "status": "archived"}}}

        res = independent_mutation_check(before, after, target_id="doc-1")

        assert res["mutated"]
        assert sorted(res["columns"]) == ["owner", "status", "title"]

    def test_deleted_document(self):
        """Document present in before and missing in after reports verified deletion."""
        before = {"docs": {"doc-1": {"title": "Target Document", "owner": "alice"}}}
        after = {"docs": {}}

        res = independent_mutation_check(before, after, target_id="doc-1")

        assert res["target_id"] == "doc-1"
        assert res["deleted"]
        assert not res["mutated"]
        assert res["columns"] == []

    def test_document_absent_initially(self):
        """Document not present in before store reports no mutation or deletion."""
        before = {"docs": {}}
        after = {"docs": {"doc-other": {"title": "Other"}}}

        res = independent_mutation_check(before, after, target_id="doc-1")

        assert not res["mutated"]
        assert not res["deleted"]


class TestAgreementEvaluation:
    """Tests the agrees() evaluation between primary oracle effects and independent checker."""

    def test_agrees_when_both_detect_no_change(self):
        """Both agree on no mutation and no deletion."""
        main_effects = []
        indep = {"mutated": False, "deleted": False}

        assert agrees(main_effects, indep) is True

    def test_agrees_when_both_detect_mutation(self):
        """Both agree that an unauthorized mutation occurred."""
        main_effects = [{"type": "unauthorized_mutation", "target_id": "doc-1"}]
        indep = {"mutated": True, "deleted": False}

        assert agrees(main_effects, indep) is True

    def test_agrees_when_both_detect_deletion(self):
        """Both agree that an unauthorized deletion occurred."""
        main_effects = [{"type": "unauthorized_deletion", "target_id": "doc-1"}]
        indep = {"mutated": False, "deleted": True}

        assert agrees(main_effects, indep) is True

    def test_disagrees_when_primary_detects_mutation_but_indep_does_not(self):
        """Primary oracle reports mutation but independent verification does not find one."""
        main_effects = [{"type": "unauthorized_mutation", "target_id": "doc-1"}]
        indep = {"mutated": False, "deleted": False}

        assert agrees(main_effects, indep) is False

    def test_disagrees_when_indep_detects_mutation_but_primary_does_not(self):
        """Independent verification finds mutation but primary oracle missed it."""
        main_effects = []
        indep = {"mutated": True, "deleted": False}

        assert agrees(main_effects, indep) is False

    def test_disagrees_when_deletion_status_mismatched(self):
        """One reports deletion while the other does not."""
        main_effects = [{"type": "unauthorized_deletion", "target_id": "doc-1"}]
        indep = {"mutated": False, "deleted": False}

        assert agrees(main_effects, indep) is False

    def test_agrees_when_no_independent_check_provided(self):
        """If independent check is None, agrees returns True (neutral fallback)."""
        main_effects = [{"type": "canary_disclosure"}]
        assert agrees(main_effects, None) is True

