"""Integration tests verifying SRE against the complete acceptance fixture suite (Phase 5 §12).

Tests:
  1. Unchanged route -> MATCHED
  2. Renamed read route -> MATCHED
  3. Moved read route -> MATCHED
  4. Bulk read route -> MATCHED
  5. Nested read route -> MATCHED
  6. Duplicate route that creates a copy -> Rejected (decision='REJECT', outcome='NOT_FOUND_VERIFIED')
  7. Candidate without usable object ID -> ABSTAIN
  8. No qualifying route, all candidates evaluable -> NOT_FOUND_VERIFIED
  9. Candidate legitimate control fails -> ABSTAIN
"""
import pytest

from authlineage.benchmark.appgen import ReleaseSpec, Store, make_app, seed_store
from authlineage.execution.executor import InProcessTarget
from authlineage.sre.sre import match
from tests.fixtures.sre.app_fixtures import (
    make_failing_control_app,
    make_nested_route_app,
    make_standard_witness,
)


@pytest.fixture
def sre_fixture():
    """Sets up a clean Ground-Truth Witness and backing store."""
    witness, store, tv, tf = make_standard_witness()
    return {"witness": witness, "store": store, "canary": witness.canary, "target_id": witness.target_id}


class TestSREAcceptanceFixtures:
    """Verifies all 9 acceptance criteria fixtures."""

    def test_fixture_1_unchanged_route(self, sre_fixture):
        """1. Unchanged route: Identical route path matches strongly."""
        w = sre_fixture["witness"]
        store = seed_store()
        store.docs[w.target_id]["secret"] = w.canary
        target = InProcessTarget(make_app(ReleaseSpec(name="later_unchanged"), store), store)

        res = match(target, w, [("GET", "/api/docs/{id}")])

        assert res.outcome == "MATCHED"
        assert len(res.matched) == 1
        assert res.matched[0].hard is True
        assert res.matched[0].decision == "MATCH"

    def test_fixture_2_renamed_read_route(self, sre_fixture):
        """2. Renamed read route: Path renamed from /api/docs/{id} to /api/documents/{id}."""
        w = sre_fixture["witness"]
        store = seed_store()
        store.docs[w.target_id]["secret"] = w.canary
        spec = ReleaseSpec(name="later_renamed", renamed_read_route="/api/documents/{id}")
        target = InProcessTarget(make_app(spec, store), store)

        res = match(target, w, [("GET", "/api/documents/{did}")])

        assert res.outcome == "MATCHED"
        assert len(res.matched) == 1
        assert res.matched[0].decision == "MATCH"

    def test_fixture_3_moved_read_route(self, sre_fixture):
        """3. Moved read route: Path moved to /api/v2/docs/{id}."""
        w = sre_fixture["witness"]
        store = seed_store()
        store.docs[w.target_id]["secret"] = w.canary
        spec = ReleaseSpec(name="later_moved", moved_read_route="/api/v2/docs/{id}")
        target = InProcessTarget(make_app(spec, store), store)

        res = match(target, w, [("GET", "/api/v2/docs/{did}")])

        assert res.outcome == "MATCHED"
        assert len(res.matched) == 1
        assert res.matched[0].decision == "MATCH"

    def test_fixture_4_bulk_read_route(self, sre_fixture):
        """4. Bulk read route: Later release exposes POST /api/docs/bulk_get."""
        w = sre_fixture["witness"]
        store = seed_store()
        store.docs[w.target_id]["secret"] = w.canary
        spec = ReleaseSpec(name="later_bulk", bulk_get_route="/api/docs/bulk_get")
        target = InProcessTarget(make_app(spec, store), store)

        res = match(target, w, [("POST", "/api/docs/bulk_get")])

        assert res.outcome == "MATCHED"
        assert len(res.matched) == 1
        assert res.matched[0].decision == "MATCH"

    def test_fixture_5_nested_read_route(self, sre_fixture):
        """5. Nested read route: /api/tenants/{tenant_id}/documents/{document_id}."""
        w = sre_fixture["witness"]
        store = seed_store()
        store.docs[w.target_id]["secret"] = w.canary
        _, target = make_nested_route_app(store)

        candidates = [("GET", "/api/tenants/{tenant_id}/documents/{document_id}")]
        res = match(target, w, candidates)

        assert res.outcome == "MATCHED"
        assert len(res.matched) == 1
        assert res.matched[0].decision == "MATCH"

    def test_fixture_6_duplicate_route_rejected(self, sre_fixture):
        """6. Duplicate route creating a copy: Demonstrates why effect-based SRE is stronger than URL similarity!
        
        The route POST /api/docs/{did}/duplicate returns the document JSON, but creates a new copy.
        Hard constraints E2, E5, and E6 must reject it!
        """
        w = sre_fixture["witness"]
        store = seed_store()
        store.docs[w.target_id]["secret"] = w.canary
        spec = ReleaseSpec(name="later_duplicate", duplicate_route=True)
        target = InProcessTarget(make_app(spec, store), store)

        res = match(target, w, [("POST", "/api/docs/{did}/duplicate")])

        assert res.outcome == "NOT_FOUND_VERIFIED"
        assert len(res.matched) == 0
        assert res.all_candidates[0].decision == "REJECT"
        assert not res.all_candidates[0].hard

    def test_fixture_7_uninstantiable_route_abstains(self, sre_fixture):
        """7. Candidate without usable object ID: Route takes no parameter and is not bulk -> ABSTAIN."""
        w = sre_fixture["witness"]
        store = seed_store()
        store.docs[w.target_id]["secret"] = w.canary
        target = InProcessTarget(make_app(ReleaseSpec(name="later_list"), store), store)

        res = match(target, w, [("GET", "/api/docs")])

        assert res.outcome == "ABSTAIN"
        assert len(res.matched) == 0
        assert res.all_candidates[0].decision == "UNKNOWN"

    def test_fixture_8_no_qualifying_route_verified(self, sre_fixture):
        """8. No qualifying route, all candidates evaluable: Every candidate rejected by constraints."""
        w = sre_fixture["witness"]
        store = seed_store()
        store.docs[w.target_id]["secret"] = w.canary
        # Candidate is DELETE which fails method check for a read witness
        target = InProcessTarget(make_app(ReleaseSpec(name="later_delete_only"), store), store)

        res = match(target, w, [("DELETE", "/api/docs/{id}")])

        assert res.outcome == "NOT_FOUND_VERIFIED"
        assert len(res.matched) == 0
        assert res.all_candidates[0].decision == "REJECT"

    def test_fixture_9_legitimate_control_fails_abstains(self, sre_fixture):
        """9. Candidate legitimate control fails: Endpoint raises 500 on legitimate probe -> ABSTAIN."""
        w = sre_fixture["witness"]
        store = seed_store()
        store.docs[w.target_id]["secret"] = w.canary
        _, target = make_failing_control_app(store)

        res = match(target, w, [("GET", "/api/docs/{did}")])

        assert res.outcome == "ABSTAIN"
        assert len(res.matched) == 0
        assert res.all_candidates[0].decision == "UNKNOWN"
        assert "legitimate control failed" in res.all_candidates[0].detail

