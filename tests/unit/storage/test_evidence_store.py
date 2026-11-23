"""Unit tests for Content-Addressed Evidence Storage (Phase 7 §3.6)."""
import os
import shutil
import tempfile
import pytest

from authlineage.storage import (
    ContentAddressedStore,
    HashMismatchError,
    InvalidRecordError,
    PathTraversalError,
    RecordNotFoundError,
    canonicalize_json,
    compute_content_hash,
    deserialize_record,
    serialize_record,
)


@pytest.fixture
def temp_store():
    tmp_dir = tempfile.mkdtemp()
    store = ContentAddressedStore(root=tmp_dir)
    yield store
    if os.path.exists(tmp_dir):
        shutil.rmtree(tmp_dir)


def test_stable_hashes_and_byte_identical_serialization():
    # Two records with different key insertion order and transient timestamps
    r1 = {
        "b_field": "value",
        "a_field": 123,
        "created_at": "2026-11-22T00:00:00Z",
        "nested": {"z": 1, "m": [3, 2, 1]},
    }
    r2 = {
        "a_field": 123,
        "nested": {"m": [3, 2, 1], "z": 1},
        "created_at": "2026-11-22T12:34:56Z",  # Different timestamp
        "b_field": "value",
    }
    # Hashing with omit_transient=True must produce identical hashes
    h1 = compute_content_hash(r1, omit_transient=True)
    h2 = compute_content_hash(r2, omit_transient=True)
    assert h1 == h2
    assert len(h1) == 64


def test_put_and_successful_retrieval(temp_store):
    record = {
        "finding_id": "find_001",
        "route": "/api/v1/users",
        "method": "GET",
        "effect": "DATA_LEAK",
    }
    c_hash = temp_store.put(
        record=record,
        record_type="oracle_observation",
        project_id="proj_store_test",
        release_id="rel_v2",
    )
    assert temp_store.exists(c_hash)

    # Retrieval
    envelope = temp_store.get(c_hash)
    assert envelope["content_hash"] == c_hash
    assert envelope["record_type"] == "oracle_observation"
    assert envelope["record"]["finding_id"] == "find_001"
    assert envelope["provenance"]["project_id"] == "proj_store_test"


def test_identical_record_deduplication(temp_store):
    record = {"op": "test_op", "count": 42}
    h1 = temp_store.put(record=record, record_type="test")
    h2 = temp_store.put(record=record, record_type="test")
    assert h1 == h2

    # Should only create one file on disk
    matching_files = list(temp_store.root.glob(f"*/{h1}.json"))
    assert len(matching_files) == 1


def test_record_not_found(temp_store):
    fake_hash = "a" * 64
    with pytest.raises(RecordNotFoundError):
        temp_store.get(fake_hash)


def test_hash_mismatch_and_corruption_detection(temp_store):
    record = {"data": "authentic_data"}
    c_hash = temp_store.put(record=record, record_type="tamper_test")

    # Manually corrupt file on disk
    file_path = temp_store._safe_path(c_hash)
    raw_data = deserialize_record(file_path.read_bytes())
    raw_data["record"]["data"] = "TAMPERED_DATA"
    file_path.write_bytes(serialize_record(raw_data))

    # Verification must fail
    assert not temp_store.verify(c_hash)

    # Retrieval must raise HashMismatchError
    with pytest.raises(HashMismatchError):
        temp_store.get(c_hash)


def test_path_traversal_prevention(temp_store):
    with pytest.raises(PathTraversalError):
        temp_store._safe_path("../../../etc/passwd")

    with pytest.raises(PathTraversalError):
        temp_store._safe_path("invalid_short_hash")


def test_secret_redaction_in_store(temp_store):
    record_with_secret = {
        "username": "alice",
        "password": "SUPER_SECRET_PLAINTEXT_PASSWORD",
        "auth_token": "bearer eyJhbGciOiJIUzI1NiJ9...",
        "role": "admin",
    }
    c_hash = temp_store.put(record=record_with_secret, record_type="credential_record")
    stored = temp_store.get(c_hash)
    stored_rec = stored["record"]

    # Sensitive fields must be sanitized / redacted
    assert stored_rec["password"] == "[REDACTED_SENSITIVE_FIELD]"
    assert stored_rec["auth_token"] == "[REDACTED_SENSITIVE_FIELD]"
    assert "SUPER_SECRET_PLAINTEXT_PASSWORD" not in str(stored)


def test_export_and_import_verification(temp_store):
    # Store initial record
    parent_hash = temp_store.put({"parent": "root_data"}, record_type="root")
    child_hash = temp_store.put(
        {"child": "derived_data"},
        record_type="derived",
        parent_hashes=[parent_hash],
    )

    # Export manifest
    manifest = temp_store.export_manifest([parent_hash, child_hash])
    assert manifest["record_count"] == 2
    assert "manifest_hash" in manifest

    # Create fresh store and import record
    tmp_dir2 = tempfile.mkdtemp()
    store2 = ContentAddressedStore(root=tmp_dir2)
    try:
        exported_str = temp_store.export_record(child_hash)
        imported_hash = store2.import_record(exported_str)
        assert imported_hash == child_hash
        assert store2.exists(child_hash)

        # Check provenance preserved
        prov = store2.get_provenance(child_hash)
        assert parent_hash in prov["parent_evidence_references"]
    finally:
        if os.path.exists(tmp_dir2):
            shutil.rmtree(tmp_dir2)


def test_invalid_record_input(temp_store):
    with pytest.raises(InvalidRecordError):
        temp_store.put("not a dict", record_type="invalid")  # type: ignore

