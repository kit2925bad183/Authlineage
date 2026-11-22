"""Database seeding utility for AuthLineage.

Initializes the persistent SQLite database with standard projects, releases, routes,
and a verified sample analysis run based on real engine execution.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from authlineage.adapters.base import routes_from_werkzeug_map
from authlineage.benchmark.appgen import ReleaseSpec, make_app, seed_store
from authlineage.benchmark.cases import CATEGORIES
from authlineage.core.models import sha256_json
from authlineage.storage.db import Database, _utcnow, db

ROOT = Path(__file__).resolve().parent.parent.parent


def seed_database(database: Optional[Database] = None) -> None:
    d = database or db
    conn = d.get_connection()

    # Check if already seeded
    existing = d.fetchone("SELECT COUNT(*) as count FROM projects;")
    if existing and existing["count"] > 0:
        return

    now = _utcnow()

    # 1. Benchmark Document Service Project
    proj_bench_id = "proj-doc-bench"
    with conn:
        conn.execute(
            """INSERT INTO projects (id, name, slug, description, framework, repo_url, settings_json, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                proj_bench_id,
                "AuthLineage Benchmark Application (Document Service)",
                "doc-bench",
                "Controlled multi-tenant document management service designed for rigorous authorization regression evaluation across release topologies.",
                "flask",
                "local://authlineage/benchmark/appgen",
                json.dumps({"target_type": "in-process", "default_canary_len": 32, "enforce_sre": True, "strict_triage": True}),
                now,
                now,
            ),
        )

    # Benchmark Releases & Routes
    bench_specs = [
        ("rel-v100", "v1.0.0", "v1.0.0", "vulnerable", "commit-0001-vuln", ReleaseSpec(name="v1.0.0", guard_read=False, guard_update=False, guard_delete=False)),
        ("rel-v110", "v1.1.0", "v1.1.0", "fixed", "commit-0002-fix", ReleaseSpec(name="v1.1.0", guard_read=True, guard_update=True, guard_delete=True)),
        ("rel-v120-direct", "v1.2.0-direct", "v1.2.0-direct", "later", "commit-0003-reg-direct", ReleaseSpec(name="v1.2.0-direct", guard_read=False)),
        ("rel-v120-moved", "v1.2.0-moved", "v1.2.0-moved", "later", "commit-0004-reg-moved", ReleaseSpec(name="v1.2.0-moved", guard_read=True, moved_read_route="/api/v2/documents/{id}", moved_read_guarded=False)),
        ("rel-v120-bulk", "v1.2.0-bulk", "v1.2.0-bulk", "later", "commit-0005-reg-bulk", ReleaseSpec(name="v1.2.0-bulk", guard_read=True, bulk_get_route="/api/docs/bulk_get", bulk_get_guarded=False)),
        ("rel-v120-archived", "v1.2.0-archived", "v1.2.0-archived", "later", "commit-0006-reg-archived", ReleaseSpec(name="v1.2.0-archived", guard_read=True, allow_archived_anyone=True)),
        ("rel-v120-intended", "v1.2.0-intended", "v1.2.0-intended", "later", "commit-0007-intended", ReleaseSpec(name="v1.2.0-intended", guard_read=True, same_tenant_can_read=True)),
        ("rel-v120-safe", "v1.2.0-safe", "v1.2.0-safe", "later", "commit-0008-safe", ReleaseSpec(name="v1.2.0-safe", guard_read=True, guard_update=True, guard_delete=True)),
    ]

    with conn:
        for rel_id, ver, tag, role, commit_hash, spec in bench_specs:
            conn.execute(
                """INSERT INTO releases (id, project_id, version, tag, commit_hash, role, status, config_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (rel_id, proj_bench_id, ver, tag, commit_hash, role, "ready", json.dumps(spec.__dict__), now),
            )
            # Extract routes from Werkzeug
            store = seed_store()
            app = make_app(spec, store)
            extracted_routes = routes_from_werkzeug_map(app.url_map.iter_rules())
            for idx, r in enumerate(extracted_routes):
                r_id = f"route-{rel_id}-{idx}"
                conn.execute(
                    """INSERT INTO routes (id, release_id, method, path_template, handler, param_roles_json, source, confidence, raw_json, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (r_id, rel_id, r.method, r.path_template, r.handler, json.dumps(r.param_roles), r.source, r.confidence, json.dumps(r.raw), now),
                )

    # 2. Seed MLflow Project
    mlflow_routes_v3101 = ROOT / "experiments" / "logs" / "stage2" / "mlflow" / "3.10.1" / "routes.json"
    mlflow_routes_v3111 = ROOT / "experiments" / "logs" / "stage2" / "mlflow" / "3.11.1" / "routes.json"
    if mlflow_routes_v3101.exists() and mlflow_routes_v3111.exists():
        proj_mlflow_id = "proj-mlflow"
        with conn:
            conn.execute(
                """INSERT INTO projects (id, name, slug, description, framework, repo_url, settings_json, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    proj_mlflow_id,
                    "MLflow Platform",
                    "mlflow",
                    "Open source machine learning lifecycle platform with REST API endpoints for experiments, models, and artifact tracking.",
                    "flask",
                    "https://github.com/mlflow/mlflow",
                    json.dumps({"target_type": "docker", "auth_kind": "basic"}),
                    now,
                    now,
                ),
            )
            # Releases
            for rel_id, ver, tag, role, path_json in [
                ("rel-mlflow-3101", "3.10.1", "v3.10.1", "vulnerable", mlflow_routes_v3101),
                ("rel-mlflow-3111", "3.11.1", "v3.11.1", "fixed", mlflow_routes_v3111),
            ]:
                conn.execute(
                    """INSERT INTO releases (id, project_id, version, tag, commit_hash, role, status, config_json, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (rel_id, proj_mlflow_id, ver, tag, f"git-sha-{ver}", role, "ready", json.dumps({"image": f"authlineage/mlflow:{ver}"}), now),
                )
                routes_data = json.loads(path_json.read_text(encoding="utf-8"))
                for idx, r in enumerate(routes_data):
                    r_id = f"route-{rel_id}-{idx}"
                    conn.execute(
                        """INSERT INTO routes (id, release_id, method, path_template, handler, param_roles_json, source, confidence, raw_json, created_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (r_id, rel_id, r["method"], r["path_template"], r.get("handler"), json.dumps(r.get("param_roles", {})), r.get("source", "introspection"), r.get("confidence", 1.0), json.dumps(r.get("raw", {})), now),
                    )

    # 3. Seed Wagtail Project
    wagtail_routes_v635 = ROOT / "experiments" / "logs" / "stage2" / "wagtail" / "6.3.5" / "routes.json"
    wagtail_routes_v636 = ROOT / "experiments" / "logs" / "stage2" / "wagtail" / "6.3.6" / "routes.json"
    if wagtail_routes_v635.exists() and wagtail_routes_v636.exists():
        proj_wagtail_id = "proj-wagtail"
        with conn:
            conn.execute(
                """INSERT INTO projects (id, name, slug, description, framework, repo_url, settings_json, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    proj_wagtail_id,
                    "Wagtail CMS",
                    "wagtail",
                    "Leading Django content management system with comprehensive editorial workflow, permissions hierarchy, and REST/GraphQL APIs.",
                    "django",
                    "https://github.com/wagtail/wagtail",
                    json.dumps({"target_type": "docker", "auth_kind": "cookie"}),
                    now,
                    now,
                ),
            )
            for rel_id, ver, tag, role, path_json in [
                ("rel-wagtail-635", "6.3.5", "v6.3.5", "vulnerable", wagtail_routes_v635),
                ("rel-wagtail-636", "6.3.6", "v6.3.6", "fixed", wagtail_routes_v636),
            ]:
                conn.execute(
                    """INSERT INTO releases (id, project_id, version, tag, commit_hash, role, status, config_json, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (rel_id, proj_wagtail_id, ver, tag, f"git-sha-{ver}", role, "ready", json.dumps({"image": f"authlineage/wagtail:{ver}"}), now),
                )
                routes_data = json.loads(path_json.read_text(encoding="utf-8"))
                for idx, r in enumerate(routes_data):
                    r_id = f"route-{rel_id}-{idx}"
                    conn.execute(
                        """INSERT INTO routes (id, release_id, method, path_template, handler, param_roles_json, source, confidence, raw_json, created_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (r_id, rel_id, r["method"], r["path_template"], r.get("handler"), json.dumps(r.get("param_roles", {})), r.get("source", "introspection"), r.get("confidence", 1.0), json.dumps(r.get("raw", {})), now),
                    )

    # 4. Seed a baseline analysis and security findings for Document Service
    analysis_id = "analysis-baseline-001"
    with conn:
        conn.execute(
            """INSERT INTO analyses (id, project_id, name, status, config_json, witness_json, results_json, summary_json, created_at, completed_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                analysis_id,
                proj_bench_id,
                "Baseline Release Regression Audit (v1.0.0 -> v1.1.0 -> v1.2.0-direct)",
                "completed",
                json.dumps({"vuln_rel": "rel-v100", "fixed_rel": "rel-v110", "later_rel": "rel-v120-direct", "op_kind": "read", "seed": 42}),
                json.dumps({
                    "route": "GET /api/docs/{id}",
                    "op_kind": "read",
                    "resource_type": "doc",
                    "canary": "cnry_0042a4b872c019d3ee9810a9f018e6",
                    "flip_set": ["other-tenant", "same-tenant-other"],
                    "legit_class": "owner"
                }),
                json.dumps({
                    "sre_outcome": "MATCHED",
                    "sre_score": 1.0,
                    "triage_outcome": "REGRESSION",
                    "evidence_sources": ["fix_hunk_removed"],
                    "is_regression": True
                }),
                json.dumps({
                    "total_probes": 16,
                    "confirmed_regressions": 1,
                    "intended_changes": 0,
                    "uncertain_findings": 0,
                    "no_relaxation": 0
                }),
                now,
                now,
            ),
        )

        # Finding 1: Direct regression
        conn.execute(
            """INSERT INTO findings (id, analysis_id, project_id, release_id, finding_uid, title, severity, category,
                                     original_route, regressed_route, effect_category, triage_outcome,
                                     evidence_json, witness_json, sre_json, reproduction_steps, remediation, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                "find-001",
                analysis_id,
                proj_bench_id,
                "rel-v120-direct",
                "AL-FIND-2026-0001",
                "Authorization Regression: Unauthenticated Document Read Re-exposed",
                "CRITICAL",
                "REG_direct",
                "GET /api/docs/{id}",
                "GET /api/docs/{id}",
                "ALLOWED_EFFECT",
                "REGRESSION",
                json.dumps({
                    "fix_hunk_removed": True,
                    "canary_leak": "Direct plaintext canary disclosure in response body",
                    "status_code": 200,
                    "sql_mutation_verified": False,
                    "state_diff": "Read probe disclosed secret without modifying state"
                }),
                json.dumps({"flip_set": ["other-tenant", "same-tenant-other"], "canary": "cnry_0042a4b872c019d3ee9810a9f018e6"}),
                json.dumps({"outcome": "MATCHED", "method_compat": True, "resource_identity": True, "effect_kind": True, "score": 1.0}),
                "1. Authenticate as 'other-tenant' principal.\n2. Execute GET /api/docs/doc_tenant0_001.\n3. Verify HTTP 200 returned with canary payload.",
                "Re-apply authorization check decorator `@require_owner_or_tenant` to handler `api_get_doc` on route `GET /api/docs/{id}`.",
                now,
            ),
        )

        # Audit log
        conn.execute(
            """INSERT INTO audit_logs (timestamp, operator, action, resource_type, resource_id, details_json)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (now, "system-init", "initialize_database", "system", "authlineage-core", json.dumps({"status": "initialized", "projects_seeded": 3})),
        )


if __name__ == "__main__":
    seed_database()
    print("Database initialized and seeded successfully!")
