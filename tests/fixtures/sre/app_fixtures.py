"""Acceptance and integration test fixtures for SRE (Phase 5 §12).

Provides reusable fixtures for:
  1. Unchanged route
  2. Renamed read route
  3. Moved read route
  4. Bulk read route
  5. Nested read route (/api/tenants/{tenant_id}/documents/{document_id})
  6. Duplicate route creating a copy (hard negative)
  7. Candidate without usable object ID (uninstantiable)
  8. No qualifying route (all rejected)
  9. Legitimate control failure (endpoint error/denial)
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
from flask import Flask, jsonify, request

from authlineage.benchmark.appgen import ReleaseSpec, Store, make_app, seed_store
from authlineage.core.enums import AuthKind
from authlineage.core.models import Principal
from authlineage.execution.executor import InProcessTarget
from authlineage.witness.witness import AuthzClass, OpDescriptor, Witness, build_witness


def make_standard_witness(
    store: Optional[Store] = None,
    op_kind: str = "read",
    transition_class: str = "none",
) -> Tuple[Witness, Store, InProcessTarget, InProcessTarget]:
    """Constructs a standard ground-truth Witness on a vulnerable/fixed pair."""
    s_vuln = store or seed_store()
    s_fixed = seed_store()

    target_id = "t0-doc-active"
    canary = "cnry_test_canary_token_123456789"
    s_vuln.docs[target_id]["secret"] = canary
    s_fixed.docs[target_id]["secret"] = canary

    tv = InProcessTarget(make_app(ReleaseSpec(name="v", guard_read=False), s_vuln), s_vuln)
    tf = InProcessTarget(make_app(ReleaseSpec(name="f", guard_read=True), s_fixed), s_fixed)

    op = OpDescriptor(kind=op_kind, resource_type="doc", transition_class=transition_class)
    legit = AuthzClass("owner", "t0-owner", target_id)
    attack = [AuthzClass("other", "t1-owner", target_id)]

    witness = build_witness(
        vuln_target=tv,
        fixed_target=tf,
        method="GET",
        path_template="/api/docs/{id}",
        op=op,
        legit=legit,
        attack_classes=attack,
        canary=canary,
        target_id=target_id,
    )
    return witness, s_fixed, tv, tf


def make_nested_route_app(store: Store) -> Tuple[Flask, InProcessTarget]:
    """Creates a test application featuring a nested route structure:
    /api/tenants/{tenant_id}/documents/{document_id}
    """
    app = Flask("nested_route_app")
    app.config["TESTING"] = True

    @app.route("/api/tenants/<tenant_id>/documents/<doc_id>", methods=["GET"])
    def get_nested_doc(tenant_id, doc_id):
        user_uid = request.headers.get("X-User")
        doc = store.docs.get(doc_id)
        if not doc or doc.get("tenant") != tenant_id:
            return jsonify({"error": "not found"}), 404
        if doc["owner_id"] != user_uid and user_uid != "admin":
            return jsonify({"error": "forbidden"}), 403
        return jsonify(doc), 200

    target = InProcessTarget(app, store=store)
    return app, target


def make_failing_control_app(store: Store) -> Tuple[Flask, InProcessTarget]:
    """Creates a test application where the candidate route fails on legitimate callers."""
    app = Flask("failing_control_app")
    app.config["TESTING"] = True

    @app.route("/api/docs/<doc_id>", methods=["GET"])
    def crashing_endpoint(doc_id):
        raise RuntimeError("Simulated internal database crash on candidate route")

    target = InProcessTarget(app, store=store)
    return app, target

