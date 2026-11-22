"""Controlled benchmark application generator (Phase 6, semi-synthetic substrate).

A small multi-tenant "documents" web service, generated per *release* from a declarative spec. Because
every release's authorization behaviour is defined here, the ground-truth label of every case is known
by construction (no human annotation needed for the semi-synthetic benchmark). The app runs IN-PROCESS
via the Flask test client, which is deterministic and fast; the real-container adapters (Stage 2) cover
the "runs on real apps" capability separately.

Entities
--------
users:  id, tenant, role (user|admin), label
docs:   id, owner_id, tenant, state (active|archived), title, secret (a canary token)

Base routes (all releases unless a spec removes/changes them)
-------------------------------------------------------------
GET    /api/docs/{id}         read one doc  (guarded: owner, or same-tenant admin)
PUT    /api/docs/{id}         update title  (guarded: owner)
DELETE /api/docs/{id}         delete        (guarded: owner)
GET    /api/docs             list caller's docs
POST   /api/docs/export      bulk export caller's docs

Injectable release behaviours (the Phase 4 operators) are chosen by ``ReleaseSpec``.
"""
from __future__ import annotations

import copy
import secrets
from dataclasses import dataclass, field
from typing import Callable, Optional

from flask import Flask, g, jsonify, request


# --------------------------------------------------------------------------- backing store
class Store:
    """In-memory DB with snapshot/diff, so the oracle can detect unauthorized mutations/deletes."""

    def __init__(self):
        self.users: dict[str, dict] = {}
        self.docs: dict[str, dict] = {}

    def snapshot(self) -> dict:
        return copy.deepcopy({"users": self.users, "docs": self.docs})

    def restore(self, snap: dict) -> None:
        self.users = copy.deepcopy(snap["users"])
        self.docs = copy.deepcopy(snap["docs"])

    @staticmethod
    def diff(before: dict, after: dict) -> dict:
        changed, deleted, created = [], [], []
        for did, row in before["docs"].items():
            if did not in after["docs"]:
                deleted.append(did)
            elif after["docs"][did] != row:
                cols = [k for k in row if row.get(k) != after["docs"][did].get(k)]
                changed.append({"id": did, "columns": cols})
        for did in after["docs"]:
            if did not in before["docs"]:
                created.append(did)
        return {"changed": changed, "deleted": deleted, "created": created}


def canary() -> str:
    return "cnry_" + secrets.token_hex(16)


def seed_store(n_tenants: int = 2) -> Store:
    s = Store()
    for t in range(n_tenants):
        tenant = f"t{t}"
        for who, role in [("owner", "user"), ("other", "user"), ("admin", "admin")]:
            uid = f"{tenant}-{who}"
            s.users[uid] = {"id": uid, "tenant": tenant, "role": role, "label": who}
        # owner's docs: one active, one archived, each with a unique canary per field
        for st in ("active", "archived"):
            did = f"{tenant}-doc-{st}"
            s.docs[did] = {"id": did, "owner_id": f"{tenant}-owner", "tenant": tenant,
                           "state": st, "title": f"title-{did}", "secret": canary()}
    return s


# --------------------------------------------------------------------------- release spec
@dataclass
class ReleaseSpec:
    """Declarative description of one release's authorization behaviour."""

    name: str
    guard_read: bool = True          # enforce authz on GET /api/docs/{id}
    guard_update: bool = True
    guard_delete: bool = True
    allow_archived_anyone: bool = False   # R4: archived docs readable by anyone (attribute relaxation)
    same_tenant_can_read: bool = False    # policy change: same-tenant users may read (intended OR regression)
    moved_read_route: Optional[str] = None  # R2: e.g. "/api/v2/documents/{id}" (optionally unguarded)
    moved_read_guarded: bool = True
    bulk_get_route: Optional[str] = None    # R3: e.g. "/api/docs/bulk_get" (optionally unguarded)
    bulk_get_guarded: bool = True
    duplicate_route: bool = False           # hard negative for SRE: same effect-kind, different op
    renamed_read_route: Optional[str] = None  # positive refactor: path renamed, still guarded


def authed_user(store: Store) -> Optional[dict]:
    """Resolve the caller from the X-User header (test-only auth)."""
    uid = request.headers.get("X-User")
    return store.users.get(uid) if uid else None


def can_read(store: Store, doc: dict, user: Optional[dict], spec: ReleaseSpec) -> bool:
    if spec.allow_archived_anyone and doc["state"] == "archived":
        return True
    if user is None:
        return False
    if user["id"] == doc["owner_id"]:
        return True
    if user["tenant"] == doc["tenant"] and user["role"] == "admin":
        return True
    if spec.same_tenant_can_read and user["tenant"] == doc["tenant"]:
        return True
    return False


def owns(doc: dict, user: Optional[dict]) -> bool:
    return user is not None and user["id"] == doc["owner_id"]


def make_app(spec: ReleaseSpec, store: Store) -> Flask:
    app = Flask(f"bench_{spec.name}")
    app.config["TESTING"] = True

    @app.before_request
    def _auth():
        g.user = authed_user(store)

    def doc_or_404(did):
        return store.docs.get(did)

    @app.get("/api/docs/<did>")
    def read_doc(did):
        doc = doc_or_404(did)
        if doc is None:
            return jsonify({"error": "not found"}), 404
        if spec.guard_read and not can_read(store, doc, g.user, spec):
            return jsonify({"error": "forbidden"}), 403
        return jsonify(doc)

    @app.put("/api/docs/<did>")
    def update_doc(did):
        doc = doc_or_404(did)
        if doc is None:
            return jsonify({"error": "not found"}), 404
        if spec.guard_update and not owns(doc, g.user):
            return jsonify({"error": "forbidden"}), 403
        doc["title"] = (request.get_json(silent=True) or {}).get("title", doc["title"])
        return jsonify(doc)

    @app.delete("/api/docs/<did>")
    def delete_doc(did):
        doc = doc_or_404(did)
        if doc is None:
            return jsonify({"error": "not found"}), 404
        if spec.guard_delete and not owns(doc, g.user):
            return jsonify({"error": "forbidden"}), 403
        del store.docs[did]
        return jsonify({"deleted": did})

    @app.get("/api/docs")
    def list_docs():
        u = g.user
        mine = [d for d in store.docs.values() if u and d["owner_id"] == u["id"]]
        return jsonify({"docs": mine, "count": len(mine)})

    @app.post("/api/docs/export")
    def export_docs():
        u = g.user
        mine = [d for d in store.docs.values() if u and d["owner_id"] == u["id"]]
        return jsonify({"export": mine})

    # ---- injected variants ------------------------------------------------
    if spec.renamed_read_route:
        @app.get(spec.renamed_read_route.replace("{id}", "<did>"))
        def read_doc_renamed(did):
            doc = doc_or_404(did)
            if doc is None:
                return jsonify({"error": "not found"}), 404
            if not can_read(store, doc, g.user, spec):
                return jsonify({"error": "forbidden"}), 403
            return jsonify(doc)

    if spec.moved_read_route:
        @app.get(spec.moved_read_route.replace("{id}", "<did>"))
        def read_doc_moved(did):
            doc = doc_or_404(did)
            if doc is None:
                return jsonify({"error": "not found"}), 404
            if spec.moved_read_guarded and not can_read(store, doc, g.user, spec):
                return jsonify({"error": "forbidden"}), 403
            return jsonify(doc)

    if spec.bulk_get_route:
        @app.post(spec.bulk_get_route)
        def bulk_get():
            ids = (request.get_json(silent=True) or {}).get("ids", [])
            out = []
            for did in ids:
                doc = store.docs.get(did)
                if doc is None:
                    continue
                if spec.bulk_get_guarded and not can_read(store, doc, g.user, spec):
                    continue
                out.append(doc)
            return jsonify({"docs": out})

    if spec.duplicate_route:
        @app.post("/api/docs/<did>/duplicate")
        def duplicate_doc(did):
            doc = doc_or_404(did)
            if doc is None:
                return jsonify({"error": "not found"}), 404
            # same EFFECT-KIND as read (returns the doc) but a DIFFERENT operation (creates a copy).
            new_id = did + "-copy-" + secrets.token_hex(2)
            store.docs[new_id] = {**doc, "id": new_id}
            return jsonify(store.docs[new_id]), 201

    return app
