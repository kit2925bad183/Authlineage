"""Integration tests for state restoration lifecycle (Phase 4 §D2, §E2 C8).

Verifies the mandatory non-contamination cycle:
  SNAPSHOT -> PROBE -> DIFF -> RESTORE -> VERIFY
Guarantees that state changes are isolated and cleaned up, ensuring reproducibility
and non-contamination across consecutive probes.
"""
import copy
from typing import Any, Dict
import pytest
from flask import Flask, jsonify, request

from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal
from authlineage.execution.exceptions import ExecutionError, StateRestorationError
from authlineage.execution.executor import execute_with_lifecycle
from authlineage.execution.targets import InProcessTarget


class MockDocumentStore:
    """In-memory transactional document store supporting deep-copy snapshot and restore."""

    def __init__(self, initial_data: Dict[str, Any]) -> None:
        self._data = copy.deepcopy(initial_data)
        self.should_fail_restore = False

    def get(self, doc_id: str) -> Any:
        return self._data.get("docs", {}).get(doc_id)

    def set(self, doc_id: str, doc: Any) -> None:
        self._data.setdefault("docs", {})[doc_id] = copy.deepcopy(doc)

    def delete(self, doc_id: str) -> None:
        if "docs" in self._data and doc_id in self._data["docs"]:
            del self._data["docs"][doc_id]

    def snapshot(self) -> Dict[str, Any]:
        return copy.deepcopy(self._data)

    def restore(self, snap: Dict[str, Any]) -> None:
        if self.should_fail_restore:
            raise RuntimeError("Database connection lost during restoration rollback")
        self._data = copy.deepcopy(snap)

    def raw_data(self) -> Dict[str, Any]:
        return self._data


def diff_store(snap_before: Dict[str, Any], snap_after: Dict[str, Any]) -> Dict[str, Any]:
    """Computes changes and deletions between snapshots."""
    b_docs = snap_before.get("docs", {})
    a_docs = snap_after.get("docs", {})

    changed = []
    for k, v in a_docs.items():
        if k in b_docs and b_docs[k] != v:
            cols = [col for col in v if b_docs[k].get(col) != v.get(col)]
            changed.append({"id": k, "columns": cols})

    deleted = [k for k in b_docs if k not in a_docs]

    return {"changed": changed, "deleted": deleted}


@pytest.fixture
def test_env():
    """Sets up a Flask application backed by a MockDocumentStore."""
    store = MockDocumentStore({
        "docs": {
            "doc-1": {"title": "Original Document", "secret": "CANARY_SECRET_123", "owner": "alice"},
            "doc-2": {"title": "Second Document", "secret": "CANARY_SECRET_456", "owner": "bob"},
        }
    })

    app = Flask("test_restoration_app")

    @app.route("/doc/<doc_id>", methods=["GET"])
    def get_doc(doc_id):
        user = request.headers.get("X-User")
        doc = store.get(doc_id)
        if not doc:
            return jsonify({"error": "not found"}), 404
        if doc["owner"] != user and user != "admin":
            return jsonify({"error": "forbidden"}), 403
        return jsonify(doc), 200

    @app.route("/doc/<doc_id>", methods=["PUT", "POST"])
    def update_doc(doc_id):
        user = request.headers.get("X-User")
        doc = store.get(doc_id)
        if not doc:
            return jsonify({"error": "not found"}), 404
        if doc["owner"] != user and user != "admin":
            return jsonify({"error": "forbidden"}), 403
        payload = request.get_json() or {}
        doc.update(payload)
        store.set(doc_id, doc)
        return jsonify(doc), 200

    @app.route("/doc/<doc_id>", methods=["DELETE"])
    def delete_doc(doc_id):
        user = request.headers.get("X-User")
        doc = store.get(doc_id)
        if not doc:
            return jsonify({"error": "not found"}), 404
        if doc["owner"] != user and user != "admin":
            return jsonify({"error": "forbidden"}), 403
        store.delete(doc_id)
        return jsonify({"deleted": True}), 200

    @app.route("/crash", methods=["POST"])
    def crash():
        # Mutates state before crashing
        store.set("doc-1", {"title": "Corrupted before crash"})
        raise RuntimeError("Fatal application crash inside request handler")

    target = InProcessTarget(app, store=store)
    admin_principal = Principal(label="admin", auth_kind=AuthKind.BEARER, username="admin")
    attacker_principal = Principal(label="attacker", auth_kind=AuthKind.BEARER, username="mallory")

    return {
        "app": app,
        "store": store,
        "target": target,
        "admin": admin_principal,
        "attacker": attacker_principal,
    }


class TestStateRestorationLifecycle:
    """Verifies that execute_with_lifecycle preserves store non-contamination."""

    def test_state_restored_after_successful_get(self, test_env):
        """Read-only GET probe preserves identical state."""
        target = test_env["target"]
        store = test_env["store"]
        admin = test_env["admin"]

        obs, diff, rest = execute_with_lifecycle(
            target=target,
            method="GET",
            path="/doc/doc-1",
            principal=admin,
            diff_fn=diff_store,
        )

        assert obs.status == 200
        assert rest.success
        assert diff == {"changed": [], "deleted": []}
        assert store.get("doc-1")["title"] == "Original Document"

    def test_state_restored_after_mutation(self, test_env):
        """POST mutation is captured in diff and subsequently rolled back to pristine snapshot."""
        target = test_env["target"]
        store = test_env["store"]
        admin = test_env["admin"]

        obs, diff, rest = execute_with_lifecycle(
            target=target,
            method="POST",
            path="/doc/doc-1",
            principal=admin,
            body={"title": "Hacked Title Modified"},
            diff_fn=diff_store,
        )

        assert obs.status == 200
        assert rest.success
        # Diff captured the title modification
        assert diff is not None
        assert len(diff["changed"]) == 1
        assert diff["changed"][0]["id"] == "doc-1"
        assert "title" in diff["changed"][0]["columns"]

        # Crucial check: Post-lifecycle, the store was restored to its pristine initial title!
        restored_doc = store.get("doc-1")
        assert restored_doc["title"] == "Original Document"

    def test_state_restored_after_deletion(self, test_env):
        """DELETE is captured in diff and subsequently restored back into the store."""
        target = test_env["target"]
        store = test_env["store"]
        admin = test_env["admin"]

        obs, diff, rest = execute_with_lifecycle(
            target=target,
            method="DELETE",
            path="/doc/doc-1",
            principal=admin,
            diff_fn=diff_store,
        )

        assert obs.status == 200
        assert rest.success
        assert diff is not None
        assert "doc-1" in diff["deleted"]

        # Crucial check: Post-lifecycle, the deleted document exists again with original secret!
        assert store.get("doc-1") is not None
        assert store.get("doc-1")["secret"] == "CANARY_SECRET_123"

    def test_state_restored_after_execution_crash(self, test_env):
        """Guaranteed finally block restores state even when endpoint crashes with 500."""
        target = test_env["target"]
        store = test_env["store"]
        admin = test_env["admin"]

        obs, diff, rest = execute_with_lifecycle(
            target=target,
            method="POST",
            path="/crash",
            principal=admin,
            diff_fn=diff_store,
        )

        assert obs.status == 500
        assert rest.success
        # State corrupted before the crash must be restored to original
        assert store.get("doc-1")["title"] == "Original Document"

    def test_restoration_failure_raises_state_restoration_error(self, test_env):
        """When store.restore fails, execute_with_lifecycle raises StateRestorationError."""
        target = test_env["target"]
        store = test_env["store"]
        admin = test_env["admin"]

        store.should_fail_restore = True

        with pytest.raises(StateRestorationError) as exc_info:
            execute_with_lifecycle(
                target=target,
                method="POST",
                path="/doc/doc-1",
                principal=admin,
                body={"title": "Test Title"},
                diff_fn=diff_store,
            )

        assert "State restoration failed" in str(exc_info.value)

    def test_subsequent_probe_receives_clean_initial_state(self, test_env):
        """Two consecutive probes: first modifies state, second observes pristine state."""
        target = test_env["target"]
        store = test_env["store"]
        admin = test_env["admin"]
        attacker = test_env["attacker"]

        # Probe 1: Admin mutates title
        obs1, diff1, rest1 = execute_with_lifecycle(
            target=target,
            method="POST",
            path="/doc/doc-1",
            principal=admin,
            body={"title": "Compromised By Probe 1"},
            diff_fn=diff_store,
        )
        assert obs1.status == 200
        assert rest1.success

        # Probe 2: Attacker reads doc-1 (denied 403)
        obs2, diff2, rest2 = execute_with_lifecycle(
            target=target,
            method="GET",
            path="/doc/doc-1",
            principal=attacker,
            diff_fn=diff_store,
        )
        assert obs2.status == 403
        assert rest2.success

        # Final verification: store still contains pristine original document
        assert store.get("doc-1")["title"] == "Original Document"

