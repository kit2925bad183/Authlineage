"""Ground truth definitions constructed by declarative design (Phase 7 §4.3).

Ground truth is established strictly by construction, completely independent
of AuthLineage's predictions, ensuring scientific and experimental integrity.
"""
from __future__ import annotations

from typing import Any, Dict


def get_ground_truth(category: str) -> Dict[str, Any]:
    """Returns the immutable ground-truth contract for a benchmark category."""
    if category == "REG_direct":
        return {
            "is_regression": True,
            "triage_label": "REGRESSION",
            "expected_sre_mapping": "/api/docs/{id}",
            "expected_first_affected_release": "later",
            "expected_localization_result": "LOCALIZED",
            "evidence": {"fix_hunk_removed": True},
            "archived": False,
            "later_spec_kwargs": {"guard_read": False},
        }

    if category == "REG_moved":
        return {
            "is_regression": True,
            "triage_label": "REGRESSION",
            "expected_sre_mapping": "/api/v2/documents/{id}",
            "expected_first_affected_release": "later",
            "expected_localization_result": "LOCALIZED",
            "evidence": {"relaxation_localized": True},
            "archived": False,
            "later_spec_kwargs": {
                "guard_read": True,
                "moved_read_route": "/api/v2/documents/{id}",
                "moved_read_guarded": False,
            },
        }

    if category == "REG_bulk":
        return {
            "is_regression": True,
            "triage_label": "REGRESSION",
            "expected_sre_mapping": "/api/docs/bulk_get",
            "expected_first_affected_release": "later",
            "expected_localization_result": "LOCALIZED",
            "evidence": {"relaxation_localized": True},
            "archived": False,
            "later_spec_kwargs": {
                "guard_read": True,
                "bulk_get_route": "/api/docs/bulk_get",
                "bulk_get_guarded": False,
            },
        }

    if category == "REG_archived":
        return {
            "is_regression": True,
            "triage_label": "REGRESSION",
            "expected_sre_mapping": "/api/docs/{id}",
            "expected_first_affected_release": "later",
            "expected_localization_result": "LOCALIZED",
            "evidence": {"fix_hunk_removed": True},
            "archived": True,
            "later_spec_kwargs": {
                "guard_read": True,
                "allow_archived_anyone": True,
            },
        }

    if category == "INTENDED":
        return {
            "is_regression": False,
            "triage_label": "INTENDED",
            "expected_sre_mapping": None,
            "expected_first_affected_release": None,
            "expected_localization_result": "NO_REGRESSION_OBSERVED",
            "evidence": {
                "release_note_intent": True,
                "changelog_intent": True,
                "test_asserts_new_access": True,
            },
            "archived": False,
            "later_spec_kwargs": {
                "guard_read": True,
                "same_tenant_can_read": True,
            },
        }

    if category == "UNCERTAIN":
        return {
            "is_regression": False,
            "triage_label": "UNCERTAIN",
            "expected_sre_mapping": None,
            "expected_first_affected_release": None,
            "expected_localization_result": "NO_REGRESSION_OBSERVED",
            "evidence": {"commit_msg_intent": True},
            "archived": False,
            "later_spec_kwargs": {
                "guard_read": True,
                "same_tenant_can_read": True,
            },
        }

    if category == "NOCHANGE":
        return {
            "is_regression": False,
            "triage_label": "NO_RELAXATION",
            "expected_sre_mapping": None,
            "expected_first_affected_release": None,
            "expected_localization_result": "NO_REGRESSION_OBSERVED",
            "evidence": {},
            "archived": False,
            "later_spec_kwargs": {"guard_read": True},
        }

    raise ValueError(f"Unknown benchmark category: '{category}'")

