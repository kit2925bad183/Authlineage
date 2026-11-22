"""Unit tests for AuthLineage deterministic JSON hashing engine."""
from __future__ import annotations

import pytest

from authlineage.core.exceptions import HashingError
from authlineage.core.hashing import sha256_json
from authlineage.core.models import Provenance


class TestHashingEngine:
    def test_key_ordering_independence(self):
        d1 = {"z": 100, "a": 1, "m": {"sub_b": 2, "sub_a": 1}}
        d2 = {"a": 1, "m": {"sub_a": 1, "sub_b": 2}, "z": 100}
        assert sha256_json(d1) == sha256_json(d2)

    def test_list_order_sensitivity(self):
        # In JSON arrays, element order carries semantic meaning and must produce distinct hashes
        l1 = [1, 2, 3]
        l2 = [3, 2, 1]
        assert sha256_json(l1) != sha256_json(l2)

    def test_nested_structures_determinism(self):
        nested = {
            "version": "1.0",
            "items": [
                {"id": 1, "tags": ["auth", "bac"]},
                {"id": 2, "tags": ["rbac", "idor"]},
            ],
            "metadata": {"active": True, "count": 2},
        }
        h1 = sha256_json(nested)
        h2 = sha256_json(nested)
        assert h1 == h2
        assert len(h1) == 64

    def test_unicode_handling(self):
        # Multilingual strings, emojis, special characters
        data = {"title": "Sécurité d'autorisation", "symbol": "α-β-γ", "emoji": "🔒"}
        h = sha256_json(data)
        assert len(h) == 64
        # Same data serializes identically
        assert sha256_json(data) == h

    def test_empty_objects(self):
        h_empty_dict = sha256_json({})
        h_empty_list = sha256_json([])
        assert len(h_empty_dict) == 64
        assert len(h_empty_list) == 64
        assert h_empty_dict != h_empty_list

    def test_pydantic_model_hashing(self):
        prov1 = Provenance(tool_commit="abc1234", operator="op1", created_at="2026-11-22T10:00:00+00:00")
        prov2 = Provenance(tool_commit="abc1234", operator="op1", created_at="2026-11-22T10:00:00+00:00")
        assert sha256_json(prov1) == sha256_json(prov2)

    def test_unsupported_types_rejected(self):
        # Sets are non-deterministic and must raise HashingError rather than silently coercing
        with pytest.raises(HashingError):
            sha256_json({"bad_set": {1, 2, 3}})

        # Functions must raise HashingError
        with pytest.raises(HashingError):
            sha256_json({"callback": lambda x: x})

        # Complex numbers must raise HashingError
        with pytest.raises(HashingError):
            sha256_json({"complex": 1 + 2j})

