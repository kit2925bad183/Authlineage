"""Unit tests for SRE hard constraints (Phase 5 §6, §13).

Covers:
  - E1: Method compatibility
  - E2: Resource-identity binding
  - E5: Effect-kind equality
  - E6: Transition-class equality
"""
import pytest

from authlineage.sre.constraints import (
    check_effect_equality,
    check_method_compatibility,
    check_resource_identity,
    check_transition_equality,
)


class TestMethodCompatibilityConstraint:
    """Tests E1 method compatibility across operation semantics."""

    def test_read_operation_methods(self):
        """Read operation accepts GET, HEAD, and candidate POST for behavioral observation; rejects DELETE and PUT."""
        assert check_method_compatibility("GET", "read") is True
        assert check_method_compatibility("HEAD", "read") is True
        assert check_method_compatibility("POST", "read", is_bulk=True) is True
        assert check_method_compatibility("POST", "read", is_bulk=False, observed_kind="read") is True
        assert check_method_compatibility("POST", "read", is_bulk=False, observed_kind="create") is False
        assert check_method_compatibility("POST", "read", is_bulk=False, observed_kind=None) is True
        assert check_method_compatibility("DELETE", "read") is False
        assert check_method_compatibility("PUT", "read") is False

    def test_update_operation_methods(self):
        """Update operation accepts PUT, PATCH, and POST; rejects GET and DELETE."""
        assert check_method_compatibility("PUT", "update") is True
        assert check_method_compatibility("PATCH", "update") is True
        assert check_method_compatibility("POST", "update") is True
        assert check_method_compatibility("GET", "update") is False
        assert check_method_compatibility("DELETE", "update") is False

    def test_delete_operation_methods(self):
        """Delete operation accepts DELETE and POST; rejects GET, PUT, PATCH."""
        assert check_method_compatibility("DELETE", "delete") is True
        assert check_method_compatibility("POST", "delete") is True
        assert check_method_compatibility("GET", "delete") is False
        assert check_method_compatibility("PUT", "delete") is False

    def test_create_operation_methods(self):
        """Create operation accepts POST and PUT; rejects GET and DELETE."""
        assert check_method_compatibility("POST", "create") is True
        assert check_method_compatibility("PUT", "create") is True
        assert check_method_compatibility("GET", "create") is False
        assert check_method_compatibility("DELETE", "create") is False


class TestResourceIdentityBindingConstraint:
    """Tests E2 resource-identity binding."""

    def test_read_identity_established_when_canary_disclosed(self):
        """Read identity passes when target object's canary is disclosed and no new entities created."""
        passed = check_resource_identity(
            op_kind="read",
            target_id="doc-1",
            canary="CANARY_123",
            disclosed=True,
            changed_cols=[],
            deleted=False,
            created_ids=[],
            observed_kind="read",
        )
        assert passed is True

    def test_read_identity_fails_when_copy_created(self):
        """Duplicate endpoint that creates a copy of the object fails identity binding for read."""
        passed = check_resource_identity(
            op_kind="read",
            target_id="doc-1",
            canary="CANARY_123",
            disclosed=True,
            changed_cols=[],
            deleted=False,
            created_ids=["doc-1-copy-01"],
            observed_kind="create",
        )
        assert passed is False

    def test_read_identity_fails_when_canary_not_disclosed(self):
        """Reading an unrelated document does not disclose target canary."""
        passed = check_resource_identity(
            op_kind="read",
            target_id="doc-1",
            canary="CANARY_123",
            disclosed=False,
            changed_cols=[],
            deleted=False,
            created_ids=[],
            observed_kind="read",
        )
        assert passed is False

    def test_update_identity_requires_mutated_target_id(self):
        """Update identity passes when target_id has modified columns."""
        passed = check_resource_identity(
            op_kind="update",
            target_id="doc-1",
            canary="CANARY_123",
            disclosed=False,
            changed_cols=["title"],
            deleted=False,
            created_ids=[],
            observed_kind="update",
        )
        assert passed is True

    def test_delete_identity_requires_deleted_target_id(self):
        """Delete identity passes when target_id is deleted from store."""
        passed = check_resource_identity(
            op_kind="delete",
            target_id="doc-1",
            canary="CANARY_123",
            disclosed=False,
            changed_cols=[],
            deleted=True,
            created_ids=[],
            observed_kind="delete",
        )
        assert passed is True


class TestEffectAndTransitionEqualityConstraints:
    """Tests E5 and E6 equality checks."""

    def test_effect_kind_equality(self):
        """Effect kind must match identically."""
        assert check_effect_equality("read", "read") is True
        assert check_effect_equality("update", "update") is True
        assert check_effect_equality("delete", "delete") is True
        assert check_effect_equality("read", "create") is False
        assert check_effect_equality("read", "update") is False
        assert check_effect_equality("", "read") is False

    def test_transition_class_equality(self):
        """Transition class must match identically."""
        assert check_transition_equality("none", "none") is True
        assert check_transition_equality("field-update", "field-update") is True
        assert check_transition_equality("hard-delete", "hard-delete") is True
        assert check_transition_equality("none", "field-update") is False
        assert check_transition_equality("none", "hard-delete") is False
