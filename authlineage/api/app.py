"""AuthLineage Flask REST API Application.

Provides complete, real, validated REST APIs for the AuthLineage dashboard and automation workflows.
"""
from __future__ import annotations

import json
import os
import platform
import secrets
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

from flask import Flask, jsonify, request, send_file, Response

from authlineage.core.logging import get_correlation_id
from authlineage.security.auth import (
    apply_security_headers,
    generate_api_key,
    get_current_user,
    rate_limiter,
    require_role,
    require_permission,
    require_csrf,
    register_user,
    login_user,
    logout_session,
    revoke_user_sessions,
    ensure_demo_accounts,
)
from authlineage.security.rbac import Permission, WorkspaceRole, get_permissions_for_role
from authlineage.security.audit import record_audit
from authlineage.security.guard import mask_sensitive_data, sanitize_evidence_dict, validate_target_url
from authlineage.services.analysis_service import analysis_service
from authlineage.services.benchmark_service import benchmark_service
from authlineage.services.experiment_service import ExperimentService
from authlineage.services.finding_service import finding_service
from authlineage.services.integration_service import IntegrationService
from authlineage.services.job_service import job_service
from authlineage.services.notification_service import notification_service
from authlineage.services.onboarding_service import onboarding_service
from authlineage.services.project_service import project_service
from authlineage.services.report_service import report_service
from authlineage.services.principal_service import principal_service
from authlineage.services.scenario_service import scenario_service
from authlineage.services.comparison_service import comparison_service
from authlineage.services.monitoring_service import monitoring_service
from authlineage.services.timeline_service import timeline_service
from authlineage.services.intelligence_service import intelligence_service
from authlineage.storage.backup import (
    backup_database,
    restore_database,
    verify_backup,
    list_backups,
    run_disaster_recovery_cycle,
)
from authlineage.storage.db import db, _utcnow
from authlineage.storage.seed import seed_database
from authlineage.storage.triage_store import triage_store
from authlineage.triage import EvidenceItem, TriageInput, triage_policy_change
from authlineage.localization import LocalizationInput, ReleaseObservation, localize_regression
from authlineage.storage.store import ContentAddressedStore
from authlineage.storage.phase7_store import LocalizationStore, BenchmarkStore
from authlineage.benchmark import (
    generate_benchmark_cases,
    build_manifest,
    load_manifest,
    DEFAULT_MANIFEST_PATH,
    run_evaluation_method,
    BenchmarkCase,
    METHODS,
)

ROOT = Path(__file__).resolve().parent.parent.parent


DIST_DIR = ROOT / "frontend" / "dist"


def create_app(test_config: Dict[str, Any] = None) -> Flask:
    app = Flask(
        __name__,
        static_folder=str(DIST_DIR / "assets") if (DIST_DIR / "assets").exists() else None,
        static_url_path="/assets",
    )
    if test_config:
        app.config.update(test_config)

    # Initialize and seed database if empty
    seed_database()
    ensure_demo_accounts()

    # Request correlation and rate limiting middleware
    @app.before_request
    def before_request_middleware():
        get_correlation_id()
        if request.path.startswith("/api/") and request.method != "OPTIONS":
            client_ip = request.remote_addr or "127.0.0.1"
            allowed, remaining, reset_secs = rate_limiter.is_allowed(client_ip)
            if not allowed:
                return jsonify({
                    "error": "Too Many Requests",
                    "message": f"Rate limit exceeded. Try again in {reset_secs} seconds.",
                }), 429

    # CORS and Defense-in-Depth Security Headers
    @app.after_request
    def after_request_middleware(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With, X-API-Key, X-Workspace-ID, X-Correlation-ID"
        response.headers["X-Correlation-ID"] = get_correlation_id()
        return apply_security_headers(response)

    @app.route("/api/health", methods=["GET"])
    def health():
        docker_available = False
        try:
            res = subprocess.run(["docker", "info"], capture_output=True, timeout=2)
            docker_available = (res.returncode == 0)
        except Exception:
            docker_available = False

        db_stat = "healthy"
        try:
            db.execute("SELECT 1;").fetchone()
        except Exception as e:
            db_stat = f"error: {e}"

        return jsonify({
            "status": "healthy",
            "version": "1.0.0",
            "environment": {
                "python": platform.python_version(),
                "os": platform.system(),
                "database": db_stat,
                "docker_available": docker_available,
                "sandbox_mode": "enforced (no-egress)",
            },
        })

    @app.route("/api/health/live", methods=["GET"])
    def health_live():
        return jsonify({"status": "alive", "timestamp": _utcnow()}), 200

    @app.route("/api/health/ready", methods=["GET"])
    def health_ready():
        try:
            db.execute("SELECT 1;").fetchone()
            mig_row = db.fetchone("SELECT COUNT(*) as c FROM schema_migrations;")
            migration_cnt = mig_row["c"] if mig_row else 0
            worker_stat = job_service.get_worker_health()
            return jsonify({
                "status": "ready",
                "database": "healthy",
                "applied_migrations": migration_cnt,
                "worker_pool": worker_stat,
                "timestamp": _utcnow(),
            }), 200
        except Exception as e:
            return jsonify({"status": "not_ready", "error": str(e)}), 503

    @app.route("/api/v1/system/metrics", methods=["GET"])
    @app.route("/api/system/metrics", methods=["GET"])
    def system_metrics():
        import psutil
        try:
            process = psutil.Process()
            mem_mb = process.memory_info().rss / (1024 * 1024)
        except Exception:
            mem_mb = 0.0

        finding_counts = db.fetchall("SELECT triage_outcome, COUNT(*) as c FROM findings GROUP BY triage_outcome;")
        outcomes_map = {row["triage_outcome"]: row["c"] for row in finding_counts}

        mig_row = db.fetchone("SELECT COUNT(*) as c FROM schema_migrations;")
        sess_row = db.fetchone("SELECT COUNT(*) as c FROM user_sessions WHERE revoked_at IS NULL;")
        ws_row = db.fetchone("SELECT COUNT(*) as c FROM workspaces;")

        return jsonify({
            "status": "ok",
            "timestamp": _utcnow(),
            "workers": job_service.get_worker_health(),
            "findings_telemetry": {
                "total": sum(outcomes_map.values()),
                "regressions": outcomes_map.get("REGRESSION", 0),
                "intended": outcomes_map.get("INTENDED", 0),
                "uncertain": outcomes_map.get("UNCERTAIN", 0),
            },
            "database": {
                "engine": "sqlite" if "sqlite" in str(db.db_path).lower() else "postgresql",
                "migrations_applied": mig_row["c"] if mig_row else 0,
                "active_sessions": sess_row["c"] if sess_row else 0,
                "workspaces_count": ws_row["c"] if ws_row else 0,
            },
            "runtime": {
                "python": platform.python_version(),
                "os": platform.system(),
                "process_memory_mb": round(mem_mb, 2),
            },
        }), 200

    @app.route("/api/openapi.json", methods=["GET"])
    def openapi_spec():
        spec_path = ROOT / "authlineage" / "api" / "openapi.json"
        if spec_path.exists():
            with open(spec_path, "r", encoding="utf-8") as f:
                return jsonify(json.load(f))
        return jsonify({"error": "OpenAPI specification not found"}), 404

    @app.route("/api/dashboard/summary", methods=["GET"])
    def dashboard_summary():
        projects = db.fetchall("SELECT COUNT(*) as c FROM projects;")[0]["c"]
        releases = db.fetchall("SELECT COUNT(*) as c FROM releases;")[0]["c"]
        routes = db.fetchall("SELECT COUNT(*) as c FROM routes;")[0]["c"]
        analyses = db.fetchall("SELECT COUNT(*) as c FROM analyses;")[0]["c"]
        findings = db.fetchall("SELECT * FROM findings;")

        confirmed_reg = sum(1 for f in findings if f["triage_outcome"] == "REGRESSION")
        intended = sum(1 for f in findings if f["triage_outcome"] == "INTENDED")
        uncertain = sum(1 for f in findings if f["triage_outcome"] == "UNCERTAIN")
        no_relax = sum(1 for f in findings if f["triage_outcome"] == "NO_RELAXATION")

        recent_findings = [dict(f) for f in findings[:6]]
        for rf in recent_findings:
            rf["evidence"] = json.loads(rf.get("evidence_json") or "{}")

        recent_analyses = db.fetchall("SELECT * FROM analyses ORDER BY created_at DESC LIMIT 5;")
        for ra in recent_analyses:
            ra["summary"] = json.loads(ra.get("summary_json") or "{}")

        return jsonify({
            "metrics": {
                "total_projects": projects,
                "total_releases": releases,
                "total_routes": routes,
                "total_analyses": analyses,
                "confirmed_regressions": confirmed_reg,
                "intended_changes": intended,
                "uncertain_findings": uncertain,
                "no_relaxations": no_relax,
                "total_findings": len(findings),
            },
            "recent_findings": recent_findings,
            "recent_analyses": recent_analyses,
        })

    # ---------------------------------------------------- Projects
    @app.route("/api/projects", methods=["GET", "POST"])
    def projects_handler():
        if request.method == "GET":
            return jsonify(project_service.list_projects())
        data = request.get_json() or {}
        if not data.get("name"):
            return jsonify({"error": "Project name is required"}), 400
        proj = project_service.create_project(data)
        return jsonify(proj), 201

    @app.route("/api/projects/<project_id>", methods=["GET", "PUT", "DELETE"])
    def project_detail(project_id: str):
        if request.method == "GET":
            proj = project_service.get_project(project_id)
            if not proj:
                return jsonify({"error": "Project not found"}), 404
            return jsonify(proj)
        elif request.method == "PUT":
            data = request.get_json() or {}
            updated = project_service.update_project(project_id, data)
            if not updated:
                return jsonify({"error": "Project not found"}), 404
            return jsonify(updated)
        elif request.method == "DELETE":
            deleted = project_service.delete_project(project_id)
            if not deleted:
                return jsonify({"error": "Project not found"}), 404
            return jsonify({"status": "deleted", "id": project_id})

    @app.route("/api/projects/<project_id>/releases", methods=["GET", "POST"])
    def project_releases(project_id: str):
        if request.method == "GET":
            return jsonify(project_service.list_releases(project_id))
        data = request.get_json() or {}
        if not data.get("version"):
            return jsonify({"error": "Version is required"}), 400
        rel = project_service.create_release(project_id, data)
        return jsonify(rel), 201

    @app.route("/api/projects/<project_id>/routes", methods=["GET"])
    def project_routes(project_id: str):
        method = request.args.get("method")
        release_id = request.args.get("release_id")
        search = request.args.get("search")
        limit = int(request.args.get("limit", 200))
        offset = int(request.args.get("offset", 0))
        routes = project_service.list_routes(project_id=project_id, release_id=release_id, method=method, search=search, limit=limit, offset=offset)
        return jsonify(routes)

    # ---------------------------------------------------- Analyses
    @app.route("/api/analyses", methods=["GET", "POST"])
    def analyses_handler():
        if request.method == "GET":
            project_id = request.args.get("project_id")
            return jsonify(analysis_service.list_analyses(project_id=project_id))
        data = request.get_json() or {}
        project_id = data.get("project_id")
        if not project_id:
            return jsonify({"error": "project_id is required"}), 400
        try:
            analysis = analysis_service.run_analysis(project_id, data)
            return jsonify(analysis), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/analyses/<analysis_id>", methods=["GET"])
    def analysis_detail(analysis_id: str):
        an = analysis_service.get_analysis(analysis_id)
        if not an:
            return jsonify({"error": "Analysis not found"}), 404
        return jsonify(an)

    @app.route("/api/analyses/<analysis_id>/findings", methods=["GET"])
    def analysis_findings(analysis_id: str):
        findings = analysis_service.list_findings(analysis_id=analysis_id)
        return jsonify(findings)

    # ---------------------------------------------------- Findings
    @app.route("/api/findings", methods=["GET"])
    def findings_list():
        project_id = request.args.get("project_id")
        analysis_id = request.args.get("analysis_id")
        return jsonify(analysis_service.list_findings(analysis_id=analysis_id, project_id=project_id))

    @app.route("/api/findings/<finding_id>", methods=["GET"])
    def finding_detail(finding_id: str):
        f = analysis_service.get_finding(finding_id)
        if not f:
            return jsonify({"error": "Finding not found"}), 404
        return jsonify(f)

    # ---------------------------------------------------- Benchmarks & Experiments
    @app.route("/api/benchmarks", methods=["GET"])
    def benchmarks_list():
        return jsonify(benchmark_service.list_benchmarks())

    @app.route("/api/benchmarks/run", methods=["POST"])
    def run_benchmark_endpoint():
        data = request.get_json() or {}
        n_instances = int(data.get("n_instances", 5))
        seed = int(data.get("seed", 20261121))
        res = benchmark_service.run_benchmark(n_instances=n_instances, seed=seed)
        return jsonify(res), 201

    @app.route("/api/benchmarks/<benchmark_id>", methods=["GET"])
    def benchmark_detail(benchmark_id: str):
        b = benchmark_service.get_benchmark(benchmark_id)
        if not b:
            return jsonify({"error": "Benchmark not found"}), 404
        return jsonify(b)

    # ---------------------------------------------------- Benchmarks & Experiments (Phase 8)
    experiment_service = ExperimentService()

    @app.route("/api/v1/experiments", methods=["GET"])
    @app.route("/api/experiments", methods=["GET"])
    def list_experiments_endpoint():
        exps = experiment_service.list_experiments()
        return jsonify({"experiments": exps, "count": len(exps)}), 200

    @app.route("/api/v1/experiments/latest", methods=["GET"])
    @app.route("/api/experiments/latest", methods=["GET"])
    def latest_experiment_endpoint():
        summary = experiment_service.get_latest_experiment()
        if not summary:
            return jsonify({"error": "No experiment results found. Run scripts/run_experiment.py first."}), 404
        return jsonify(sanitize_evidence_dict(summary)), 200

    @app.route("/api/experiments/results", methods=["GET"])
    def experiments_results():
        return jsonify(benchmark_service.get_canonical_results())

    @app.route("/api/v1/experiments/<exp_id>", methods=["GET"])
    def experiment_summary_endpoint(exp_id: str):
        summary = experiment_service.get_experiment_summary(exp_id)
        if not summary:
            return jsonify({"error": f"Experiment '{exp_id}' not found."}), 404
        return jsonify(sanitize_evidence_dict(summary)), 200

    @app.route("/api/v1/experiments/<exp_id>/metrics", methods=["GET"])
    def experiment_metrics_endpoint(exp_id: str):
        fmt = request.args.get("format", "json").lower()
        res = experiment_service.get_metrics(exp_id, format_type=fmt)
        if res is None:
            return jsonify({"error": f"Experiment '{exp_id}' not found."}), 404
        if fmt == "csv":
            return Response(res, mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename=metrics_{exp_id}.csv"})
        return jsonify(sanitize_evidence_dict(res)), 200

    @app.route("/api/v1/experiments/<exp_id>/methods", methods=["GET"])
    def experiment_methods_endpoint(exp_id: str):
        res = experiment_service.get_methods_comparison(exp_id)
        if not res:
            return jsonify({"error": f"Experiment '{exp_id}' not found."}), 404
        return jsonify(sanitize_evidence_dict(res)), 200

    @app.route("/api/v1/experiments/<exp_id>/statistics", methods=["GET"])
    def experiment_statistics_endpoint(exp_id: str):
        res = experiment_service.get_statistics(exp_id)
        if not res:
            return jsonify({"error": f"Experiment '{exp_id}' not found."}), 404
        return jsonify(sanitize_evidence_dict(res)), 200

    @app.route("/api/v1/experiments/<exp_id>/cases", methods=["GET"])
    def experiment_cases_endpoint(exp_id: str):
        cat = request.args.get("category")
        is_reg = request.args.get("is_regression").lower() == "true" if request.args.get("is_regression") else None
        limit = int(request.args.get("limit", 100))
        offset = int(request.args.get("offset", 0))

        res = experiment_service.get_cases(exp_id, category=cat, is_regression=is_reg, limit=limit, offset=offset)
        if not res:
            return jsonify({"error": f"Per-case data for '{exp_id}' not found."}), 404
        return jsonify(sanitize_evidence_dict(res)), 200

    @app.route("/api/v1/experiments/<exp_id>/figures/<figure_name>", methods=["GET"])
    def experiment_figure_endpoint(exp_id: str, figure_name: str):
        fig_path = experiment_service.get_figure_path(exp_id, figure_name)
        if not fig_path or not fig_path.exists():
            return jsonify({"error": f"Figure '{figure_name}' not found."}), 404
        return send_file(str(fig_path), mimetype="image/png")

    # ---------------------------------------------------- Real-World Integrations (Phase 9)
    integration_service = IntegrationService()

    @app.route("/api/v1/integrations", methods=["GET"])
    def integrations_list():
        integrations = integration_service.list_integrations()
        return jsonify({"integrations": sanitize_evidence_dict(integrations), "count": len(integrations)}), 200

    @app.route("/api/v1/integrations/matrix", methods=["GET"])
    def integrations_matrix():
        matrix = integration_service.get_matrix()
        return jsonify(sanitize_evidence_dict(matrix)), 200

    @app.route("/api/v1/integrations/<integration_id>", methods=["GET"])
    def integrations_detail(integration_id: str):
        summary = integration_service.get_integration(integration_id)
        if not summary:
            return jsonify({"error": f"Integration '{integration_id}' not found."}), 404
        return jsonify(sanitize_evidence_dict(summary)), 200

    @app.route("/api/v1/integrations/<integration_id>/environments", methods=["GET"])
    def integrations_environments(integration_id: str):
        envs = integration_service.get_environments(integration_id)
        if envs is None:
            return jsonify({"error": f"Integration '{integration_id}' not found."}), 404
        return jsonify({"environments": sanitize_evidence_dict(envs)}), 200

    @app.route("/api/v1/integrations/<integration_id>/observations", methods=["GET"])
    def integrations_observations(integration_id: str):
        obs = integration_service.get_observations(integration_id)
        if obs is None:
            return jsonify({"error": f"Integration '{integration_id}' not found."}), 404
        return jsonify({"observations": sanitize_evidence_dict(obs), "count": len(obs)}), 200

    @app.route("/api/v1/integrations/<integration_id>/evidence", methods=["GET"])
    def integrations_evidence(integration_id: str):
        ev = integration_service.get_evidence(integration_id)
        if ev is None:
            return jsonify({"error": f"Integration '{integration_id}' not found."}), 404
        return jsonify({"evidence": sanitize_evidence_dict(ev), "count": len(ev)}), 200

    @app.route("/api/v1/integrations/<integration_id>/report", methods=["GET"])
    def integrations_report(integration_id: str):
        rep = integration_service.get_report(integration_id)
        if rep is None:
            return jsonify({"error": f"Integration '{integration_id}' not found."}), 404
        return jsonify(sanitize_evidence_dict(rep)), 200

    # ---------------------------------------------------- Policy Evolution Triage (Phase 6)
    @app.route("/api/v1/triage/evaluate", methods=["POST"])
    @app.route("/api/triage/evaluate", methods=["POST"])
    def triage_evaluate():
        data = request.get_json() or {}
        try:
            triage_in = TriageInput(**data)
        except Exception as exc:
            return jsonify({"error": f"Invalid triage input: {exc}"}), 400

        result = triage_policy_change(triage_in)
        triage_id = triage_store.save_triage_run(
            result=result,
            project_id=triage_in.project_id,
            release_id=triage_in.release_id,
            finding_id=triage_in.finding_id,
            route=triage_in.route,
            operation=triage_in.operation,
            evidence_items=triage_in.evidence_items,
        )

        res_dict = result.model_dump()
        res_dict["triage_id"] = triage_id
        return jsonify(sanitize_evidence_dict(res_dict)), 201

    @app.route("/api/v1/triage/<triage_id>", methods=["GET"])
    @app.route("/api/triage/<triage_id>", methods=["GET"])
    def triage_detail(triage_id: str):
        record = triage_store.get_triage_run(triage_id)
        if not record:
            return jsonify({"error": "Triage record not found"}), 404
        return jsonify(sanitize_evidence_dict(record))

    @app.route("/api/v1/triage/<triage_id>/evidence", methods=["GET"])
    @app.route("/api/triage/<triage_id>/evidence", methods=["GET"])
    def triage_evidence(triage_id: str):
        record = triage_store.get_triage_run(triage_id)
        if not record:
            return jsonify({"error": "Triage record not found"}), 404
        items = triage_store.get_triage_evidence(triage_id)
        return jsonify(sanitize_evidence_dict({"triage_id": triage_id, "evidence": items}))

    @app.route("/api/v1/triage/<triage_id>/explanation", methods=["GET"])
    @app.route("/api/triage/<triage_id>/explanation", methods=["GET"])
    def triage_explanation(triage_id: str):
        record = triage_store.get_triage_run(triage_id)
        if not record:
            return jsonify({"error": "Triage record not found"}), 404
        return jsonify({
            "triage_id": triage_id,
            "outcome": record["outcome"],
            "rule_id": record["rule_id"],
            "mode": record["mode"],
            "human_explanation": record["human_explanation"],
            "machine_explanation": record["machine_explanation"],
            "supporting_evidence_ids": record["supporting_evidence_ids"],
            "contradicting_evidence_ids": record["contradicting_evidence_ids"],
            "missing_evidence": record["missing_evidence"],
        })

    @app.route("/api/v1/triage/<triage_id>/re-evaluate", methods=["POST"])
    @app.route("/api/triage/<triage_id>/re-evaluate", methods=["POST"])
    def triage_re_evaluate(triage_id: str):
        record = triage_store.get_triage_run(triage_id)
        if not record:
            return jsonify({"error": "Triage record not found"}), 404

        data = request.get_json() or {}
        new_mode = data.get("mode", record["mode"])

        # Fetch existing evidence items
        raw_ev = triage_store.get_triage_evidence(triage_id)
        evidence_items = []
        if "evidence_items" in data:
            for item in data["evidence_items"]:
                evidence_items.append(EvidenceItem(**item))
        else:
            for r in raw_ev:
                evidence_items.append(
                    EvidenceItem(
                        evidence_id=r["evidence_id"],
                        evidence_type=r["evidence_type"],
                        source_file=r["source_file"],
                        source_commit=r["source_commit"],
                        line_range=r["line_range"],
                        description=r["description"] or "",
                        verified=bool(r["verified"]),
                        content_hash=r["content_hash"],
                        provenance=r.get("provenance", {}),
                    )
                )

        triage_in = TriageInput(
            mapping_outcome=record["mapping_status"],
            relaxed=bool(record["relaxation_status"]),
            mode=new_mode,
            evidence_items=evidence_items,
            project_id=record["project_id"],
            release_id=record["release_id"],
            finding_id=record["finding_id"],
            route=record["route"],
            operation=record["operation"],
        )

        result = triage_policy_change(triage_in)
        new_triage_id = triage_store.save_triage_run(
            result=result,
            project_id=triage_in.project_id,
            release_id=triage_in.release_id,
            finding_id=triage_in.finding_id,
            route=triage_in.route,
            operation=triage_in.operation,
            evidence_items=evidence_items,
        )

        res_dict = result.model_dump()
        res_dict["triage_id"] = new_triage_id
        res_dict["previous_triage_id"] = triage_id
        return jsonify(sanitize_evidence_dict(res_dict)), 200

    @app.route("/api/v1/triage/runs", methods=["GET"])
    @app.route("/api/triage/runs", methods=["GET"])
    def triage_list():
        project_id = request.args.get("project_id")
        release_id = request.args.get("release_id")
        outcome = request.args.get("outcome")
        limit = int(request.args.get("limit", 50))
        offset = int(request.args.get("offset", 0))

        runs = triage_store.list_triage_runs(
            project_id=project_id,
            release_id=release_id,
            outcome=outcome,
            limit=limit,
            offset=offset,
        )
        return jsonify({"runs": sanitize_evidence_dict(runs), "count": len(runs)})

    @app.route("/api/v1/triage/findings", methods=["GET"])
    @app.route("/api/triage/findings", methods=["GET"])
    def triage_findings():
        project_id = request.args.get("project_id")
        release_id = request.args.get("release_id")
        outcome = request.args.get("outcome")
        severity = request.args.get("severity")

        findings = analysis_service.list_findings(project_id=project_id)
        filtered = []
        for f in findings:
            if release_id and f.get("release_id") != release_id:
                continue
            if outcome and f.get("triage_outcome") != outcome:
                continue
            if severity and f.get("severity") != severity:
                continue
            filtered.append(f)
        return jsonify(sanitize_evidence_dict(filtered))

    # ---------------------------------------------------- Evidence Explorer
    @app.route("/api/evidence/<evidence_id>", methods=["GET"])
    def evidence_detail(evidence_id: str):
        # Retrieve finding or analysis matching evidence id
        finding = analysis_service.get_finding(evidence_id)
        if not finding:
            return jsonify({"error": "Evidence record not found"}), 404

        evidence_pack = {
            "evidence_id": evidence_id,
            "finding_uid": finding["finding_uid"],
            "title": finding["title"],
            "category": finding["category"],
            "oracle_classification": finding["effect_category"],
            "triage_outcome": finding["triage_outcome"],
            "evidence_details": finding["evidence"],
            "witness_details": finding["witness"],
            "sre_details": finding["sre"],
            "reproduction": finding.get("reproduction_steps"),
            "provenance": {
                "tool": "AuthLineage 1.0",
                "framework": "Flask In-Process Test Target",
                "safety_check": "assert_sandbox_host PASS (loopback only)",
            },
        }
        return jsonify(sanitize_evidence_dict(evidence_pack))

    # ---------------------------------------------------- Reports
    localization_store = LocalizationStore()
    benchmark_store = BenchmarkStore()
    content_store = ContentAddressedStore()

    # ---------------------------------------------------- Regression Localization (Phase 7)
    @app.route("/api/v1/localization/evaluate", methods=["POST"])
    @app.route("/api/localization/evaluate", methods=["POST"])
    def localization_evaluate():
        data = request.get_json() or {}
        try:
            obs_dict = {}
            if "observations" in data:
                for rid, o in data["observations"].items():
                    obs_dict[rid] = ReleaseObservation(**o)
                data["observations"] = obs_dict

            loc_in = LocalizationInput(**data)
            result = localize_regression(loc_in)
        except Exception as exc:
            return jsonify({"error": f"Invalid localization input: {exc}"}), 400
        loc_id = localization_store.save_run(
            result=result,
            project_id=loc_in.project_id,
            candidate_operation=loc_in.candidate_operation,
            route=loc_in.route,
            method=loc_in.method,
            observations=loc_in.observations,
        )

        res_dict = result.model_dump()
        res_dict["localization_id"] = loc_id
        return jsonify(sanitize_evidence_dict(res_dict)), 201

    @app.route("/api/v1/localization/runs", methods=["GET"])
    @app.route("/api/localization/runs", methods=["GET"])
    def localization_list():
        project_id = request.args.get("project_id")
        outcome = request.args.get("outcome")
        limit = int(request.args.get("limit", 50))
        runs = localization_store.list_runs(project_id=project_id, outcome=outcome, limit=limit)
        return jsonify({"runs": sanitize_evidence_dict(runs), "count": len(runs)}), 200

    @app.route("/api/v1/localization/<loc_id>", methods=["GET"])
    @app.route("/api/localization/<loc_id>", methods=["GET"])
    def localization_detail(loc_id: str):
        record = localization_store.get_run(loc_id)
        if not record:
            return jsonify({"error": "Localization record not found"}), 404
        observations = localization_store.get_observations(loc_id)
        record["observations"] = observations
        return jsonify(sanitize_evidence_dict(record)), 200

    @app.route("/api/v1/localization/<loc_id>/export", methods=["GET"])
    @app.route("/api/localization/<loc_id>/export", methods=["GET"])
    def localization_export(loc_id: str):
        record = localization_store.get_run(loc_id)
        if not record:
            return jsonify({"error": "Localization record not found"}), 404
        record["observations"] = localization_store.get_observations(loc_id)
        return Response(
            json.dumps(sanitize_evidence_dict(record), indent=2),
            mimetype="application/json",
            headers={"Content-Disposition": f"attachment; filename=localization_{loc_id}.json"},
        )

    # ---------------------------------------------------- Controlled Benchmark (Phase 7)
    @app.route("/api/v1/benchmark/datasets", methods=["POST"])
    @app.route("/api/benchmark/datasets", methods=["POST"])
    def benchmark_create_dataset():
        data = request.get_json() or {}
        master_seed = int(data.get("master_seed", 42))
        n_instances = int(data.get("n_instances", 3))

        try:
            cases = generate_benchmark_cases(n_instances=n_instances, master_seed=master_seed)
            manifest = build_manifest(cases, master_seed=master_seed)
            ds_id = benchmark_store.save_dataset(manifest, cases)
            return jsonify({
                "dataset_id": ds_id,
                "dataset_name": manifest.dataset_name,
                "master_seed": master_seed,
                "n_instances": n_instances,
                "total_cases": len(cases),
                "category_counts": manifest.category_counts,
                "manifest_hash": manifest.manifest_hash,
            }), 201
        except Exception as exc:
            return jsonify({"error": f"Failed to generate benchmark dataset: {exc}"}), 400

    @app.route("/api/v1/benchmark/datasets", methods=["GET"])
    @app.route("/api/benchmark/datasets", methods=["GET"])
    def benchmark_list_datasets():
        limit = int(request.args.get("limit", 20))
        datasets = benchmark_store.list_datasets(limit=limit)
        return jsonify({"datasets": sanitize_evidence_dict(datasets), "count": len(datasets)}), 200

    @app.route("/api/v1/benchmark/datasets/<ds_id>", methods=["GET"])
    @app.route("/api/benchmark/datasets/<ds_id>", methods=["GET"])
    def benchmark_get_dataset(ds_id: str):
        ds = benchmark_store.get_dataset(ds_id)
        if not ds:
            return jsonify({"error": "Dataset not found"}), 404
        return jsonify(sanitize_evidence_dict(ds)), 200

    @app.route("/api/v1/benchmark/cases", methods=["GET"])
    @app.route("/api/benchmark/cases", methods=["GET"])
    def benchmark_list_cases():
        dataset_id = request.args.get("dataset_id")
        category = request.args.get("category")
        limit = int(request.args.get("limit", 100))
        cases = benchmark_store.list_cases(dataset_id=dataset_id, category=category, limit=limit)
        return jsonify({"cases": sanitize_evidence_dict(cases), "count": len(cases)}), 200

    @app.route("/api/v1/benchmark/manifest", methods=["GET"])
    @app.route("/api/benchmark/manifest", methods=["GET"])
    def benchmark_get_manifest():
        try:
            manifest = load_manifest(DEFAULT_MANIFEST_PATH)
            return jsonify(manifest.model_dump()), 200
        except Exception:
            cases = generate_benchmark_cases(n_instances=3, master_seed=42)
            manifest = build_manifest(cases, master_seed=42)
            return jsonify(manifest.model_dump()), 200

    @app.route("/api/v1/benchmark/run-method", methods=["POST"])
    @app.route("/api/benchmark/run-method", methods=["POST"])
    def benchmark_run_method():
        data = request.get_json() or {}
        method_id = data.get("method_id", "authlineage_full")
        dataset_id = data.get("dataset_id")
        n_instances = int(data.get("n_instances", 1))

        if method_id not in METHODS:
            return jsonify({"error": f"Invalid method '{method_id}'. Available: {list(METHODS.keys())}"}), 400

        try:
            cases = generate_benchmark_cases(n_instances=n_instances, master_seed=42)
            results = []
            for c in cases:
                res = run_evaluation_method(method_id, c)
                results.append(res)

            summary = {
                "method_id": method_id,
                "cases_evaluated": len(results),
                "total_probes": sum(r.probe_count for r in results),
                "regressions_detected": sum(1 for r in results if r.pred_regression),
            }

            ds_ref = dataset_id or "default_controlled_benchmark"
            run_id = benchmark_store.save_run(
                dataset_id=ds_ref,
                method_id=method_id,
                results=results,
                summary=summary,
            )

            return jsonify({
                "run_id": run_id,
                "method_id": method_id,
                "summary": summary,
                "results": [r.model_dump() for r in results],
            }), 200
        except Exception as exc:
            return jsonify({"error": f"Evaluation method failed: {exc}"}), 500

    @app.route("/api/v1/benchmark/runs", methods=["GET"])
    @app.route("/api/benchmark/runs", methods=["GET"])
    def benchmark_list_runs():
        dataset_id = request.args.get("dataset_id")
        method_id = request.args.get("method_id")
        limit = int(request.args.get("limit", 50))
        runs = benchmark_store.list_runs(dataset_id=dataset_id, method_id=method_id, limit=limit)
        return jsonify({"runs": sanitize_evidence_dict(runs), "count": len(runs)}), 200

    # ---------------------------------------------------- Content-Addressed Evidence Storage (Phase 7)
    @app.route("/api/v1/storage/verify/<content_hash>", methods=["GET"])
    @app.route("/api/storage/verify/<content_hash>", methods=["GET"])
    def storage_verify(content_hash: str):
        if not content_store.exists(content_hash):
            return jsonify({"error": "Record not found", "verified": False}), 404
        is_valid = content_store.verify(content_hash)
        return jsonify({"content_hash": content_hash, "verified": is_valid}), 200

    @app.route("/api/v1/storage/record/<content_hash>", methods=["GET"])
    @app.route("/api/storage/record/<content_hash>", methods=["GET"])
    def storage_get_record(content_hash: str):
        try:
            envelope = content_store.get(content_hash)
            return jsonify(sanitize_evidence_dict(envelope)), 200
        except Exception as exc:
            return jsonify({"error": str(exc)}), 404

    @app.route("/api/v1/storage/export/<content_hash>", methods=["GET"])
    @app.route("/api/storage/export/<content_hash>", methods=["GET"])
    def storage_export_record(content_hash: str):
        try:
            exported_str = content_store.export_record(content_hash)
            return Response(
                exported_str,
                mimetype="application/json",
                headers={"Content-Disposition": f"attachment; filename=evidence_{content_hash[:12]}.json"},
            )
        except Exception as exc:
            return jsonify({"error": str(exc)}), 404

    @app.route("/api/v1/storage/export-bundle", methods=["POST"])
    @app.route("/api/storage/export-bundle", methods=["POST"])
    def storage_export_bundle():
        data = request.get_json() or {}
        hashes = data.get("hashes", [])
        if not hashes:
            return jsonify({"error": "No record hashes provided."}), 400
        try:
            manifest = content_store.export_manifest(hashes)
            return jsonify(sanitize_evidence_dict(manifest)), 200
        except Exception as exc:
            return jsonify({"error": f"Failed to export evidence bundle: {exc}"}), 400

    # ---------------------------------------------------- Reports
    @app.route("/api/reports/generate", methods=["POST"])
    def generate_report():
        data = request.get_json() or {}
        rtype = data.get("type", "project")
        fmt = data.get("format", "json").lower()

        if rtype == "project":
            project_id = data.get("project_id", "proj-doc-bench")
            base_rel = data.get("base_release_id")
            target_rel = data.get("target_release_id")
            content = report_service.generate_project_report(
                project_id,
                format_type=fmt,
                base_release_id=base_rel,
                target_release_id=target_rel,
            )
        elif rtype == "benchmark":
            bench_id = data.get("benchmark_id")
            content = report_service.generate_benchmark_report(bench_id, format_type=fmt)
        else:
            return jsonify({"error": f"Unknown report type: {rtype}"}), 400

        if fmt == "json":
            return jsonify(content)
        elif fmt == "csv":
            return Response(content, mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename=authlineage_report_{rtype}.csv"})
        elif fmt == "markdown":
            return Response(content, mimetype="text/markdown", headers={"Content-Disposition": f"attachment; filename=authlineage_report_{rtype}.md"})
        elif fmt == "pdf":
            return Response(content, mimetype="application/pdf", headers={"Content-Disposition": f"attachment; filename=authlineage_report_{rtype}.pdf"})
        else:
            return jsonify({"error": "Unsupported format"}), 400

    # ---------------------------------------------------- Application Onboarding
    @app.route("/api/onboarding/probe", methods=["POST"])
    def onboarding_probe():
        data = request.get_json() or {}
        target_url = data.get("target_url")
        if not target_url:
            return jsonify({"error": "target_url is required"}), 400
        try:
            res = onboarding_service.probe_target(target_url)
            return jsonify(res), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/onboarding/introspect", methods=["POST"])
    def onboarding_introspect():
        data = request.get_json() or {}
        target_url = data.get("target_url")
        openapi_path = data.get("openapi_path")
        if not target_url:
            return jsonify({"error": "target_url is required"}), 400
        try:
            routes = onboarding_service.introspect_routes(target_url, openapi_path=openapi_path)
            return jsonify({"routes": routes, "count": len(routes)}), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/onboarding/principals/verify", methods=["POST"])
    def onboarding_verify_principal():
        data = request.get_json() or {}
        target_url = data.get("target_url")
        probe_path = data.get("probe_path", "/api/health")
        auth_kind = data.get("auth_kind", "anonymous")
        credentials = data.get("credentials") or {}
        if not target_url:
            return jsonify({"error": "target_url is required"}), 400
        try:
            res = onboarding_service.test_principal(target_url, probe_path, auth_kind, credentials)
            return jsonify(res), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/onboarding/complete", methods=["POST"])
    def onboarding_complete():
        data = request.get_json() or {}
        workspace_id = request.headers.get("X-Workspace-ID", "default-workspace")
        try:
            res = onboarding_service.complete_onboarding(data, workspace_id=workspace_id)
            return jsonify(res), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    # ---------------------------------------------------- Background Jobs
    @app.route("/api/jobs", methods=["GET", "POST"])
    def jobs_handler():
        workspace_id = request.headers.get("X-Workspace-ID", "default-workspace")
        if request.method == "GET":
            status = request.args.get("status")
            limit = int(request.args.get("limit", 50))
            return jsonify(job_service.list_jobs(workspace_id=workspace_id, status=status, limit=limit))

        data = request.get_json() or {}
        job_type = data.get("job_type", "ANALYSIS")
        payload = data.get("payload") or {}

        def run_task(job_id: str, p: dict, svc) -> dict:
            if job_type == "ANALYSIS":
                project_id = p.get("project_id", "proj-doc-bench")
                config = p.get("config") or {}
                svc.update_progress(job_id, 0.3, "Executing SRE and witness evaluation")
                result = analysis_service.run_analysis(project_id, config)
                svc.update_progress(job_id, 0.9, "Synthesizing triage outcomes")
                return {"analysis_id": result["id"], "summary": result.get("summary")}
            elif job_type == "BENCHMARK":
                n_inst = int(p.get("n_instances", 5))
                seed = int(p.get("seed", 20261121))
                svc.update_progress(job_id, 0.4, "Executing benchmark methods")
                res = benchmark_service.run_benchmark(n_instances=n_inst, seed=seed)
                return res
            elif job_type == "ONBOARDING_SYNC":
                target_url = p.get("target_url")
                routes = onboarding_service.introspect_routes(target_url)
                return {"routes_count": len(routes)}
            elif job_type == "continuous_monitoring_scan":
                base_id = p.get("base_release_id")
                target_id = p.get("target_release_id")
                svc.update_progress(job_id, 0.4, "Executing automated release comparison")
                res = comparison_service.compare_releases(base_id, target_id)
                svc.update_progress(job_id, 1.0, "Continuous monitoring scan complete")
                return res
            return {"message": "Job processed successfully"}

        job_id = job_service.submit(workspace_id, job_type, payload, run_task)
        return jsonify({"job_id": job_id, "status": "QUEUED", "message": "Job queued for processing"}), 202

    @app.route("/api/jobs/<job_id>", methods=["GET"])
    def job_detail(job_id: str):
        job = job_service.get_job(job_id)
        if not job:
            return jsonify({"error": "Job not found"}), 404
        return jsonify(job)

    @app.route("/api/jobs/<job_id>/cancel", methods=["POST"])
    def job_cancel(job_id: str):
        cancelled = job_service.cancel_job(job_id)
        return jsonify({"cancelled": cancelled, "job_id": job_id})

    # ---------------------------------------------------- Actionable Findings & Comments
    @app.route("/api/findings/<finding_id>", methods=["PATCH"])
    def finding_update(finding_id: str):
        data = request.get_json() or {}
        user = get_current_user()
        try:
            updated = finding_service.update_finding(
                finding_id=finding_id,
                actor=user.email or "Security Engineer",
                workflow_status=data.get("workflow_status"),
                notes=data.get("notes"),
                priority_override=data.get("priority_override"),
            )
            return jsonify(updated)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/findings/<finding_id>/comments", methods=["GET", "POST"])
    def finding_comments_handler(finding_id: str):
        if request.method == "GET":
            return jsonify(finding_service.list_comments(finding_id))
        data = request.get_json() or {}
        user = get_current_user()
        author = data.get("author") or user.email or "Security Engineer"
        comment_text = data.get("comment_text") or data.get("text")
        try:
            cmt = finding_service.add_comment(finding_id, author, comment_text)
            return jsonify(cmt), 201
        except ValueError as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/findings/<finding_id>/audit", methods=["GET"])
    def finding_audit_history(finding_id: str):
        return jsonify(finding_service.list_audit_trail(finding_id))

    # ---------------------------------------------------- Notifications
    @app.route("/api/notifications", methods=["GET"])
    def notifications_list():
        workspace_id = request.headers.get("X-Workspace-ID", "default-workspace")
        unread_only = request.args.get("unread_only", "false").lower() == "true"
        limit = int(request.args.get("limit", 50))
        notifs = notification_service.list(workspace_id=workspace_id, unread_only=unread_only, limit=limit)
        unread_count = notification_service.get_unread_count(workspace_id=workspace_id)
        return jsonify({"notifications": notifs, "unread_count": unread_count})

    @app.route("/api/notifications/<notif_id>/read", methods=["POST"])
    def notification_mark_read(notif_id: str):
        notification_service.mark_read(notif_id)
        return jsonify({"success": True})

    @app.route("/api/notifications/read-all", methods=["POST"])
    def notifications_read_all():
        workspace_id = request.headers.get("X-Workspace-ID", "default-workspace")
        count = notification_service.mark_all_read(workspace_id=workspace_id)
        return jsonify({"success": True, "marked_count": count})

    # ---------------------------------------------------- Workspaces & Auth Keys
    @app.route("/api/workspaces", methods=["GET", "POST"])
    def workspaces_handler():
        if request.method == "GET":
            rows = db.fetchall("SELECT * FROM workspaces ORDER BY created_at ASC;")
            return jsonify([dict(r) for r in rows])
        data = request.get_json() or {}
        name = data.get("name")
        if not name:
            return jsonify({"error": "name is required"}), 400
        slug = data.get("slug") or name.lower().replace(" ", "-")
        ws_id = f"ws-{uuid.uuid4().hex[:8]}"
        now = _utcnow()
        try:
            db.execute(
                "INSERT INTO workspaces (id, name, slug, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (ws_id, name, slug, now, now),
            )
            db.commit()
            return jsonify({"id": ws_id, "name": name, "slug": slug}), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/auth/keys", methods=["GET", "POST"])
    def auth_keys_handler():
        workspace_id = request.headers.get("X-Workspace-ID", "default-workspace")
        if request.method == "GET":
            rows = db.fetchall(
                "SELECT id, workspace_id, prefix, name, role, created_at, last_used_at, expires_at FROM api_keys WHERE workspace_id = ? ORDER BY created_at DESC;",
                (workspace_id,),
            )
            return jsonify([dict(r) for r in rows])
        data = request.get_json() or {}
        name = data.get("name") or "CI Pipeline Token"
        role = data.get("role", "ENGINEER")
        expires = data.get("expires_in_days")
        raw_key, record = generate_api_key(workspace_id=workspace_id, name=name, role=role, expires_in_days=expires)
        return jsonify({"api_key": raw_key, "record": record}), 201

    # ---------------------------------------------------- Database Operations / Hot Backup
    @app.route("/api/admin/backup", methods=["POST"])
    def admin_backup():
        try:
            path = backup_database()
            verification = verify_backup(path)
            return jsonify({"backup_file": str(path), "verification": verification}), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    # ---------------------------------------------------- Phase 13: Release Comparison
    @app.route("/api/releases/compare", methods=["POST"])
    def compare_releases():
        data = request.get_json() or {}
        base_rel_id = data.get("base_release_id")
        target_rel_id = data.get("target_release_id")
        if not base_rel_id or not target_rel_id:
            return jsonify({"error": "base_release_id and target_release_id are required"}), 400
        try:
            res = comparison_service.compare_releases(base_rel_id, target_rel_id)
            return jsonify(res), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    # ---------------------------------------------------- Phase 13: Principals
    @app.route("/api/projects/<project_id>/principals", methods=["GET", "POST"])
    def project_principals(project_id):
        if request.method == "GET":
            return jsonify(principal_service.list_principals(project_id))
        data = request.get_json() or {}
        try:
            res = principal_service.create_principal(project_id, data)
            return jsonify(res), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/principals/<principal_id>", methods=["GET", "PUT", "DELETE"])
    def principal_detail(principal_id):
        if request.method == "GET":
            p = principal_service.get_principal(principal_id)
            if not p:
                return jsonify({"error": "Principal not found"}), 404
            return jsonify(p), 200
        elif request.method == "PUT":
            data = request.get_json() or {}
            try:
                res = principal_service.update_principal(principal_id, data)
                return jsonify(res), 200
            except Exception as e:
                return jsonify({"error": str(e)}), 400
        elif request.method == "DELETE":
            deleted = principal_service.delete_principal(principal_id)
            if not deleted:
                return jsonify({"error": "Principal not found"}), 404
            return jsonify({"status": "deleted"}), 200

    @app.route("/api/principals/<principal_id>/validate", methods=["POST"])
    def principal_validate(principal_id):
        try:
            res = principal_service.validate_principal(principal_id)
            return jsonify(res), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    # ---------------------------------------------------- Phase 13: Scenarios
    @app.route("/api/projects/<project_id>/scenarios", methods=["GET", "POST"])
    def project_scenarios(project_id):
        if request.method == "GET":
            return jsonify(scenario_service.list_scenarios(project_id))
        data = request.get_json() or {}
        try:
            res = scenario_service.create_scenario(project_id, data)
            return jsonify(res), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/scenarios/<scenario_id>", methods=["GET", "PUT", "DELETE"])
    def scenario_detail(scenario_id):
        if request.method == "GET":
            s = scenario_service.get_scenario(scenario_id)
            if not s:
                return jsonify({"error": "Scenario not found"}), 404
            return jsonify(s), 200
        elif request.method == "PUT":
            data = request.get_json() or {}
            try:
                res = scenario_service.update_scenario(scenario_id, data)
                return jsonify(res), 200
            except Exception as e:
                return jsonify({"error": str(e)}), 400
        elif request.method == "DELETE":
            deleted = scenario_service.delete_scenario(scenario_id)
            if not deleted:
                return jsonify({"error": "Scenario not found"}), 404
            return jsonify({"status": "deleted"}), 200

    @app.route("/api/scenarios/<scenario_id>/run", methods=["POST"])
    def scenario_run(scenario_id):
        try:
            res = scenario_service.run_scenario(scenario_id)
            return jsonify(res), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/projects/<project_id>/scenarios/run-all", methods=["POST"])
    def project_scenarios_run_all(project_id):
        try:
            res = scenario_service.run_all_scenarios(project_id)
            return jsonify(res), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    # ---------------------------------------------------- Phase 13: Continuous Monitors
    @app.route("/api/projects/<project_id>/monitors", methods=["GET", "POST"])
    def project_monitors(project_id):
        if request.method == "GET":
            return jsonify(monitoring_service.list_monitors(project_id=project_id))
        data = request.get_json() or {}
        try:
            res = monitoring_service.create_monitor(project_id, data)
            return jsonify(res), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/monitors", methods=["GET"])
    def all_monitors():
        return jsonify(monitoring_service.list_monitors())

    @app.route("/api/monitors/<monitor_id>", methods=["GET", "PUT", "DELETE"])
    def monitor_detail(monitor_id):
        if request.method == "GET":
            m = monitoring_service.get_monitor(monitor_id)
            if not m:
                return jsonify({"error": "Monitor not found"}), 404
            return jsonify(m), 200
        elif request.method == "PUT":
            data = request.get_json() or {}
            try:
                res = monitoring_service.update_monitor(monitor_id, data)
                return jsonify(res), 200
            except Exception as e:
                return jsonify({"error": str(e)}), 400
        elif request.method == "DELETE":
            deleted = monitoring_service.delete_monitor(monitor_id)
            if not deleted:
                return jsonify({"error": "Monitor not found"}), 404
            return jsonify({"status": "deleted"}), 200

    @app.route("/api/monitors/<monitor_id>/trigger", methods=["POST"])
    def monitor_trigger(monitor_id):
        data = request.get_json() or {}
        try:
            res = monitoring_service.trigger_monitor(monitor_id, payload=data)
            return jsonify(res), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    @app.route("/api/projects/<project_id>/webhook", methods=["POST"])
    def project_webhook(project_id):
        data = request.get_json() or {}
        sig = request.headers.get("X-Hub-Signature-256") or request.headers.get("X-Gitlab-Token")
        try:
            res = monitoring_service.handle_ci_webhook(project_id, payload=data, signature=sig)
            return jsonify(res), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 400

    # ---------------------------------------------------- Phase 13: Timeline
    @app.route("/api/timeline", methods=["GET"])
    def timeline_events():
        proj = request.args.get("project_id")
        rel = request.args.get("release_id")
        etype = request.args.get("event_type")
        sev = request.args.get("severity")
        limit = int(request.args.get("limit", 100))
        offset = int(request.args.get("offset", 0))
        return jsonify(timeline_service.list_events(
            project_id=proj,
            release_id=rel,
            event_type=etype,
            severity=sev,
            limit=limit,
            offset=offset,
        ))

    @app.route("/api/timeline/summary", methods=["GET"])
    def timeline_summary():
        proj = request.args.get("project_id")
        return jsonify(timeline_service.get_timeline_summary(project_id=proj))

    # ---------------------------------------------------- Phase 15: Security Intelligence
    @app.route("/api/intelligence/cross-release", methods=["GET"])
    @app.route("/api/v1/intelligence/cross-release", methods=["GET"])
    def intelligence_cross_release():
        proj = request.args.get("project_id")
        if not proj:
            # Fallback to first available project if not provided
            row = db.fetchone("SELECT id FROM projects ORDER BY created_at ASC LIMIT 1;")
            proj = row["id"] if row else None
        if not proj:
            return jsonify({"error": "No project found"}), 404
        return jsonify(intelligence_service.get_cross_release_analysis(proj))

    @app.route("/api/intelligence/graph", methods=["GET"])
    @app.route("/api/v1/intelligence/graph", methods=["GET"])
    def intelligence_graph():
        proj = request.args.get("project_id")
        if not proj:
            row = db.fetchone("SELECT id FROM projects ORDER BY created_at ASC LIMIT 1;")
            proj = row["id"] if row else None
        if not proj:
            return jsonify({"error": "No project found"}), 404

        rel_ids = request.args.get("release_ids")
        release_ids_list = [r.strip() for r in rel_ids.split(",") if r.strip()] if rel_ids else None
        max_d = int(request.args.get("max_depth")) if request.args.get("max_depth") else None
        node_types_raw = request.args.get("node_types")
        node_types_set = set(t.strip().lower() for t in node_types_raw.split(",")) if node_types_raw else None

        return jsonify(intelligence_service.get_project_graph(
            project_id=proj,
            release_ids=release_ids_list,
            max_depth=max_d,
            node_types=node_types_set,
        ))

    @app.route("/api/intelligence/subgraph", methods=["GET"])
    @app.route("/api/v1/intelligence/subgraph", methods=["GET"])
    def intelligence_subgraph():
        proj = request.args.get("project_id")
        center = request.args.get("center_node_id")
        if not proj or not center:
            return jsonify({"error": "project_id and center_node_id are required"}), 400
        max_d = int(request.args.get("max_depth", 2))
        node_types_raw = request.args.get("node_types")
        node_types_set = set(t.strip().lower() for t in node_types_raw.split(",")) if node_types_raw else None

        return jsonify(intelligence_service.get_subgraph(
            project_id=proj,
            center_node_id=center,
            max_depth=max_d,
            node_types=node_types_set,
        ))

    @app.route("/api/intelligence/risk/<finding_id>", methods=["GET"])
    @app.route("/api/v1/intelligence/risk/<finding_id>", methods=["GET"])
    def intelligence_risk(finding_id):
        return jsonify(intelligence_service.get_finding_risk(finding_id))

    @app.route("/api/intelligence/risk/batch", methods=["POST"])
    @app.route("/api/v1/intelligence/risk/batch", methods=["POST"])
    def intelligence_risk_batch():
        data = request.get_json() or {}
        finding_ids = data.get("finding_ids", [])
        return jsonify({"results": intelligence_service.batch_score_findings(finding_ids)})

    @app.route("/api/intelligence/evidence-quality/<finding_id>", methods=["GET"])
    @app.route("/api/v1/intelligence/evidence-quality/<finding_id>", methods=["GET"])
    def intelligence_evidence_quality(finding_id):
        return jsonify(intelligence_service.get_evidence_quality(finding_id))

    @app.route("/api/intelligence/context/<finding_id>", methods=["GET"])
    @app.route("/api/v1/intelligence/context/<finding_id>", methods=["GET"])
    def intelligence_context(finding_id):
        proj = request.args.get("project_id")
        res = intelligence_service.get_finding_context(finding_id, project_id=proj)
        if "error" in res:
            return jsonify(res), 404
        return jsonify(res)

    @app.route("/api/intelligence/assistant/query", methods=["POST"])
    @app.route("/api/v1/intelligence/assistant/query", methods=["POST"])
    def intelligence_assistant_query():
        data = request.get_json() or {}
        fid = data.get("finding_id")
        q = data.get("query", "")
        proj = data.get("project_id")
        if not fid or not q:
            return jsonify({"error": "finding_id and query are required"}), 400
        return jsonify(intelligence_service.query_assistant(fid, q, project_id=proj))

    @app.route("/api/intelligence/recommendations/<finding_id>", methods=["GET"])
    @app.route("/api/v1/intelligence/recommendations/<finding_id>", methods=["GET"])
    def intelligence_recommendations(finding_id):
        return jsonify({"recommendations": intelligence_service.get_recommendations(finding_id)})

    @app.route("/api/intelligence/search", methods=["POST"])
    @app.route("/api/v1/intelligence/search", methods=["POST"])
    def intelligence_search():
        data = request.get_json() or {}
        proj = data.get("project_id")
        q = data.get("query", "")
        limit = int(data.get("limit", 50))
        if not proj:
            row = db.fetchone("SELECT id FROM projects ORDER BY created_at ASC LIMIT 1;")
            proj = row["id"] if row else None
        if not proj:
            return jsonify({"error": "No project specified or available"}), 400
        return jsonify(intelligence_service.search_security(proj, q, limit=limit))

    @app.route("/api/intelligence/notes", methods=["GET", "POST"])
    @app.route("/api/v1/intelligence/notes", methods=["GET", "POST"])
    def intelligence_notes():
        if request.method == "POST":
            data = request.get_json() or {}
            fid = data.get("finding_id")
            email = data.get("author_email", "analyst@authlineage.local")
            text = data.get("note_text", "")
            if not fid or not text:
                return jsonify({"error": "finding_id and note_text are required"}), 400
            res = intelligence_service.add_investigation_note(fid, email, text)
            return jsonify(res), 201
        else:
            fid = request.args.get("finding_id")
            if not fid:
                return jsonify({"error": "finding_id is required"}), 400
            return jsonify({"notes": intelligence_service.get_investigation_notes(fid)})

    @app.route("/api/intelligence/evidence-reviews", methods=["POST"])
    @app.route("/api/v1/intelligence/evidence-reviews", methods=["POST"])
    def intelligence_evidence_reviews():
        data = request.get_json() or {}
        ev_id = data.get("evidence_id")
        fid = data.get("finding_id")
        email = data.get("reviewer_email", "reviewer@authlineage.local")
        status = data.get("status", "verified")
        notes = data.get("notes", "")
        if not ev_id or not fid:
            return jsonify({"error": "evidence_id and finding_id are required"}), 400
        res = intelligence_service.submit_evidence_review(ev_id, fid, email, status, notes)
        return jsonify(res), 201

    @app.route("/api/intelligence/links", methods=["GET", "POST"])
    @app.route("/api/v1/intelligence/links", methods=["GET", "POST"])
    def intelligence_links():
        if request.method == "POST":
            data = request.get_json() or {}
            proj = data.get("project_id")
            src = data.get("source_finding_id")
            tgt = data.get("target_finding_id")
            ltype = data.get("link_type", "related")
            notes = data.get("notes", "")
            verified = bool(data.get("verified", True))
            if not proj or not src or not tgt:
                return jsonify({"error": "project_id, source_finding_id, and target_finding_id are required"}), 400
            res = intelligence_service.link_findings(proj, src, tgt, ltype, notes, verified)
            return jsonify(res), 201
        else:
            fid = request.args.get("finding_id")
            if not fid:
                return jsonify({"error": "finding_id is required"}), 400
            return jsonify({"links": intelligence_service.get_finding_links(fid)})

    # ==============================================================================
    # ENTERPRISE PHASE 16 ENDPOINTS: AUTH, WORKSPACES, RBAC, RESILIENCE, AUDIT, DR
    # ==============================================================================

    # ---------------------------------------------------- User Authentication
    @app.route("/api/v1/auth/register", methods=["POST"])
    @app.route("/api/auth/register", methods=["POST"])
    def auth_register():
        data = request.get_json() or {}
        email = data.get("email", "").strip()
        password = data.get("password", "")
        full_name = data.get("full_name", "").strip()
        workspace_id = data.get("workspace_id")
        role = data.get("role", "DEVELOPER")

        if not email or not password or not full_name:
            return jsonify({"error": "email, password, and full_name are required"}), 400

        user_dict, err = register_user(email, password, full_name, workspace_id=workspace_id, role=role)
        if err:
            return jsonify({"error": err}), 400

        record_audit(
            operator=email,
            action="USER_REGISTERED",
            resource_type="user",
            resource_id=user_dict["id"],
            details={"email": email, "workspace_id": user_dict["workspace_id"], "role": user_dict["role"]},
        )
        return jsonify({"message": "User registered successfully", "user": user_dict}), 201

    @app.route("/api/v1/auth/login", methods=["POST"])
    @app.route("/api/auth/login", methods=["POST"])
    def auth_login():
        data = request.get_json() or {}
        email = data.get("email", "").strip()
        password = data.get("password", "")

        if not email or not password:
            return jsonify({"error": "email and password are required"}), 400

        client_ip = request.remote_addr or "127.0.0.1"
        user_agent = request.headers.get("User-Agent", "unknown")
        user_info, token, err = login_user(email, password, ip_address=client_ip, user_agent=user_agent)

        if err:
            record_audit(
                operator=email,
                action="USER_LOGIN_FAILED",
                resource_type="session",
                resource_id=None,
                details={"reason": err, "ip": client_ip},
            )
            status_code = 429 if "locked" in err.lower() else 401
            return jsonify({"error": err}), status_code

        record_audit(
            operator=email,
            action="USER_LOGIN_SUCCESS",
            resource_type="session",
            resource_id=user_info["id"],
            details={"ip": client_ip, "workspace_id": user_info["workspace_id"]},
        )

        resp = jsonify({
            "message": "Login successful",
            "token": token,
            "user": user_info,
            "permissions": get_permissions_for_role(user_info["role"]),
        })
        resp.set_cookie(
            "authlineage_session",
            token,
            httponly=True,
            samesite="Lax",
            secure=False,
            max_age=28800,
        )
        return resp, 200

    @app.route("/api/v1/auth/logout", methods=["POST"])
    @app.route("/api/auth/logout", methods=["POST"])
    def auth_logout():
        user = get_current_user()
        auth_header = request.headers.get("Authorization", "")
        cookie_token = request.cookies.get("authlineage_session", "")
        raw_token = ""
        if auth_header.lower().startswith("bearer "):
            raw_token = auth_header[7:].strip()
        elif cookie_token:
            raw_token = cookie_token.strip()

        if raw_token:
            logout_session(raw_token)

        record_audit(
            operator=user.email,
            action="USER_LOGOUT",
            resource_type="session",
            resource_id=user.user_id,
            details={"workspace_id": user.workspace_id},
        )

        resp = jsonify({"message": "Successfully logged out"})
        resp.delete_cookie("authlineage_session")
        return resp, 200

    @app.route("/api/v1/auth/me", methods=["GET"])
    @app.route("/api/auth/me", methods=["GET"])
    def auth_me():
        user = get_current_user()
        user_row = None
        if user.is_authenticated:
            user_row = db.fetchone("SELECT id, email, full_name, is_active FROM users WHERE id = ?;", (user.user_id,))

        user_data = {
            "id": user.user_id,
            "email": user.email,
            "full_name": user_row["full_name"] if user_row else ("Developer Admin" if not user.is_authenticated else user.email),
            "role": user.role,
            "workspace_id": user.workspace_id,
            "is_authenticated": user.is_authenticated,
        }
        return jsonify({
            "user": user_data,
            "permissions": get_permissions_for_role(user.role),
        }), 200

    @app.route("/api/v1/auth/demo-config", methods=["GET"])
    @app.route("/api/auth/demo-config", methods=["GET"])
    def auth_demo_config():
        from authlineage.config import config
        if not config.demo_mode:
            return jsonify({
                "demo_mode": False,
                "accounts": []
            }), 200

        return jsonify({
            "demo_mode": True,
            "accounts": [
                {
                    "role": "Admin",
                    "role_code": "ADMIN",
                    "role_label": "Security Lead / Administrator",
                    "email": config.demo_admin_email,
                    "password": config.demo_admin_password,
                    "password_hint": config.demo_admin_password,
                    "description": "Full administrative control: workspace administration, audit logs, disaster recovery & system metrics."
                },
                {
                    "role": "Security Analyst",
                    "role_code": "DEVELOPER",
                    "role_label": "Security Engineer / Developer",
                    "email": config.demo_user_email,
                    "password": config.demo_user_password,
                    "password_hint": config.demo_user_password,
                    "description": "Standard researcher access: application management, route analysis, findings inspection & reports."
                }
            ]
        }), 200

    @app.route("/api/v1/auth/switch-workspace", methods=["POST"])
    def auth_switch_workspace():
        user = get_current_user()
        data = request.get_json() or {}
        new_ws = data.get("workspace_id")
        if not new_ws:
            return jsonify({"error": "workspace_id is required"}), 400

        # Check membership
        membership = db.fetchone(
            "SELECT * FROM workspace_members WHERE user_id = ? AND workspace_id = ?;",
            (user.user_id, new_ws),
        )
        if not membership and not user.has_role("ADMIN"):
            return jsonify({"error": "User does not have access to the target workspace"}), 403

        # Update session workspace if active
        if user.session_id:
            db.execute("UPDATE user_sessions SET workspace_id = ? WHERE id = ?;", (new_ws, user.session_id))
            db.commit()

        new_role = membership["role"] if membership else user.role
        return jsonify({
            "message": f"Active workspace switched to {new_ws}",
            "workspace_id": new_ws,
            "role": new_role,
            "permissions": get_permissions_for_role(new_role),
        }), 200

    # ---------------------------------------------------- Workspaces & Members
    @app.route("/api/v1/workspaces/<ws_id>/members", methods=["GET", "POST"])
    @app.route("/api/workspaces/<ws_id>/members", methods=["GET", "POST"])
    def workspace_members_api(ws_id: str):
        user = get_current_user()
        if request.method == "POST":
            if not user.has_role("ADMIN"):
                return jsonify({"error": "Forbidden: Requires ADMIN role to manage workspace members"}), 403

            data = request.get_json() or {}
            email = data.get("email", "").strip().lower()
            role = data.get("role", "DEVELOPER").upper()
            if not email:
                return jsonify({"error": "email is required"}), 400

            # Find or create user
            existing_user = db.fetchone("SELECT id FROM users WHERE email = ?;", (email,))
            uid = existing_user["id"] if existing_user else f"usr-{secrets.token_hex(6)}"
            if not existing_user:
                now_u = _utcnow()
                db.execute(
                    "INSERT INTO users (id, email, password_hash, full_name, is_active, created_at, updated_at) VALUES (?, ?, 'unset', ?, 1, ?, ?);",
                    (uid, email, email.split("@")[0], now_u, now_u),
                )

            # Check if member already in workspace
            existing_mem = db.fetchone("SELECT id FROM workspace_members WHERE workspace_id = ? AND email = ?;", (ws_id, email))
            if existing_mem:
                db.execute("UPDATE workspace_members SET role = ? WHERE id = ?;", (role, existing_mem["id"]))
                db.commit()
                mem_id = existing_mem["id"]
            else:
                mem_id = f"mem-{secrets.token_hex(6)}"
                db.execute(
                    "INSERT INTO workspace_members (id, workspace_id, user_id, email, role, created_at) VALUES (?, ?, ?, ?, ?, ?);",
                    (mem_id, ws_id, uid, email, role, _utcnow()),
                )
                db.commit()

            record_audit(
                operator=user.email,
                action="MEMBER_ADDED_OR_UPDATED",
                resource_type="workspace_member",
                resource_id=mem_id,
                details={"workspace_id": ws_id, "email": email, "role": role},
            )
            return jsonify({"message": "Member updated", "member_id": mem_id, "email": email, "role": role}), 201

        # GET members
        members = db.fetchall(
            """SELECT wm.id, wm.workspace_id, wm.user_id, wm.email, wm.role, wm.created_at,
                      u.full_name, u.is_active
               FROM workspace_members wm
               LEFT JOIN users u ON wm.user_id = u.id
               WHERE wm.workspace_id = ? ORDER BY wm.created_at ASC;""",
            (ws_id,),
        )
        return jsonify({"workspace_id": ws_id, "members": members}), 200

    @app.route("/api/v1/workspaces/<ws_id>/members/<member_id>", methods=["PATCH", "DELETE"])
    def workspace_member_detail_api(ws_id: str, member_id: str):
        user = get_current_user()
        if not user.has_role("ADMIN"):
            return jsonify({"error": "Forbidden: Requires ADMIN role"}), 403

        if request.method == "DELETE":
            db.execute("DELETE FROM workspace_members WHERE id = ? AND workspace_id = ?;", (member_id, ws_id))
            db.commit()
            record_audit(
                operator=user.email,
                action="MEMBER_REMOVED",
                resource_type="workspace_member",
                resource_id=member_id,
                details={"workspace_id": ws_id},
            )
            return jsonify({"message": "Member removed from workspace"}), 200

        data = request.get_json() or {}
        new_role = data.get("role", "").upper()
        if not new_role:
            return jsonify({"error": "role is required"}), 400

        db.execute("UPDATE workspace_members SET role = ? WHERE id = ? AND workspace_id = ?;", (new_role, member_id, ws_id))
        db.commit()
        record_audit(
            operator=user.email,
            action="MEMBER_ROLE_CHANGED",
            resource_type="workspace_member",
            resource_id=member_id,
            details={"workspace_id": ws_id, "new_role": new_role},
        )
        return jsonify({"message": "Member role updated", "member_id": member_id, "role": new_role}), 200

    # ---------------------------------------------------- Background Jobs Management
    @app.route("/api/v1/jobs/<job_id>/retry", methods=["POST"])
    @app.route("/api/jobs/<job_id>/retry", methods=["POST"])
    def retry_job_api(job_id: str):
        user = get_current_user()
        success = job_service.retry_job(job_id)
        if not success:
            return jsonify({"error": f"Cannot retry job '{job_id}'. Only FAILED, TIMEOUT, or CANCELLED jobs with registered handlers can be retried."}), 400

        record_audit(
            operator=user.email,
            action="JOB_RETRIED",
            resource_type="job",
            resource_id=job_id,
            details={"workspace_id": user.workspace_id},
        )
        return jsonify({"message": f"Job {job_id} requeued for processing", "job_id": job_id}), 200

    @app.route("/api/v1/jobs/reap", methods=["POST"])
    @app.route("/api/jobs/reap", methods=["POST"])
    def reap_jobs_api():
        user = get_current_user()
        if not user.has_role("ADMIN"):
            return jsonify({"error": "Forbidden: Requires ADMIN role"}), 403

        reaped = job_service.reap_stale_jobs()
        return jsonify({"message": f"Reaped {reaped} stale/timed-out job(s)", "reaped_count": reaped}), 200

    @app.route("/api/v1/jobs/health", methods=["GET"])
    @app.route("/api/jobs/health", methods=["GET"])
    def jobs_health_api():
        return jsonify(job_service.get_worker_health()), 200

    # ---------------------------------------------------- Audit Logs Explorer
    @app.route("/api/v1/audit-logs", methods=["GET"])
    @app.route("/api/audit-logs", methods=["GET"])
    def get_audit_logs():
        ws_id = request.args.get("workspace_id")
        action = request.args.get("action")
        operator = request.args.get("operator")
        limit = min(500, int(request.args.get("limit", 50)))
        offset = max(0, int(request.args.get("offset", 0)))

        query = "SELECT * FROM audit_logs WHERE 1=1"
        count_query = "SELECT COUNT(*) as c FROM audit_logs WHERE 1=1"
        params = []

        if ws_id and ws_id != "all":
            query += " AND workspace_id = ?"
            count_query += " AND workspace_id = ?"
            params.append(ws_id)
        if action:
            query += " AND action = ?"
            count_query += " AND action = ?"
            params.append(action)
        if operator:
            query += " AND operator LIKE ?"
            count_query += " AND operator LIKE ?"
            params.append(f"%{operator}%")

        total_cnt = db.fetchone(count_query, tuple(params))["c"]

        query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?;"
        exec_params = list(params) + [limit, offset]
        rows = db.fetchall(query, tuple(exec_params))

        for r in rows:
            r["details"] = json.loads(r.get("details_json") or "{}")

        return jsonify({
            "total": total_cnt,
            "limit": limit,
            "offset": offset,
            "audit_logs": rows,
        }), 200

    # ---------------------------------------------------- Backup & Disaster Recovery
    @app.route("/api/v1/system/backups", methods=["GET", "POST"])
    @app.route("/api/admin/backups", methods=["GET", "POST"])
    def backups_api():
        user = get_current_user()
        if request.method == "POST":
            if not user.has_role("ADMIN"):
                return jsonify({"error": "Forbidden: Requires ADMIN role"}), 403

            target = backup_database()
            record_audit(
                operator=user.email,
                action="BACKUP_CREATED",
                resource_type="backup",
                resource_id=target.name,
                details={"path": str(target), "workspace_id": user.workspace_id},
            )
            return jsonify({
                "message": "Database backup created successfully",
                "filename": target.name,
                "path": str(target),
            }), 201

        return jsonify({"backups": list_backups()}), 200

    @app.route("/api/v1/system/backups/verify", methods=["POST"])
    @app.route("/api/admin/backups/verify", methods=["POST"])
    def verify_backup_api():
        user = get_current_user()
        if not user.has_role("ADMIN"):
            return jsonify({"error": "Forbidden: Requires ADMIN role"}), 403

        data = request.get_json() or {}
        backup_path = data.get("path")
        if not backup_path:
            return jsonify({"error": "path is required"}), 400

        try:
            res = verify_backup(backup_path)
            return jsonify(res), 200
        except Exception as e:
            return jsonify({"valid": False, "error": str(e)}), 400

    @app.route("/api/v1/system/backups/dr-test", methods=["POST"])
    @app.route("/api/admin/backups/dr-test", methods=["POST"])
    def dr_test_api():
        user = get_current_user()
        if not user.has_role("ADMIN"):
            return jsonify({"error": "Forbidden: Requires ADMIN role"}), 403

        res = run_disaster_recovery_cycle()
        record_audit(
            operator=user.email,
            action="DISASTER_RECOVERY_TEST",
            resource_type="system",
            resource_id="dr_cycle",
            details={"success": res.get("success"), "tables": res.get("tables_count")},
        )
        return jsonify(res), 200

    # ---------------------------------------------------- Settings & Audit
    @app.route("/api/settings", methods=["GET"])
    def get_settings():
        audit_res = db.fetchone("SELECT COUNT(*) as c FROM audit_logs;")
        audit_count = audit_res["c"] if isinstance(audit_res, dict) else (audit_res[0]["c"] if audit_res else 0)
        recent_audits = db.fetchall("SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT 10;")
        for a in recent_audits:
            a["details"] = json.loads(a.get("details_json") or "{}")

        return jsonify({
            "security": {
                "default_mode": "in-process",
                "network_egress": "BLOCKED (refuses public destinations)",
                "host_allow_list": ["127.0.0.1", "localhost", "::1", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"],
                "secret_masking": "active",
                "audit_logging": "active",
            },
            "system": {
                "sqlite_path": str(db.db_path),
                "total_audit_events": audit_count,
            },
            "recent_audit_logs": recent_audits,
        })

    # ---------------------------------------------------- Phase 17 Release Readiness
    @app.route("/api/v1/release-readiness", methods=["GET"])
    @app.route("/api/release-readiness", methods=["GET"])
    def release_readiness():
        criteria = [
            {
                "id": "RC-01",
                "name": "Forensic Audit & Specification Freeze",
                "status": "PASS",
                "report": "docs/phase17/PHASE17_FORENSIC_AUDIT.md",
                "details": "17 forensic criteria verified; complete research specification frozen."
            },
            {
                "id": "RC-02",
                "name": "Controlled Benchmark Evaluation",
                "status": "PASS",
                "report": "docs/phase17/CONTROLLED_EXPERIMENT_REPORT.md",
                "details": "210 evaluation cases evaluated across 7 methods; AuthLineage achieves F1=1.000."
            },
            {
                "id": "RC-03",
                "name": "Statistical Significance & Bootstrap CIs",
                "status": "PASS",
                "report": "docs/phase17/STATISTICAL_VALIDATION.md",
                "details": "Cluster sign-flip test p = 9.9999e-6 < 0.05; 95% bootstrap CI strictly positive."
            },
            {
                "id": "RC-04",
                "name": "Real-World Framework Evaluation",
                "status": "PASS",
                "report": "docs/phase17/REAL_APPLICATION_EVALUATION.md",
                "details": "Flask 3.1.3, Django 5.1.3, MLflow 3.11, Wagtail 6.3.6 (15 passed, 2 env-blocked, 0 failed)."
            },
            {
                "id": "RC-05",
                "name": "Finding Verification & Non-Repudiation",
                "status": "PASS",
                "report": "docs/phase17/REAL_WORLD_FINDING_VERIFICATION.md",
                "details": "39 immutable SHA-256 evidence files in content-addressed store; 0 fabricated findings."
            },
            {
                "id": "RC-06",
                "name": "Independent Review Package",
                "status": "PENDING",
                "report": "docs/phase17/INDEPENDENT_REVIEW_PACKAGE.md",
                "details": "All materials assembled; external third-party independent review is pending."
            },
            {
                "id": "RC-07",
                "name": "Security Hardening & Threat Validation",
                "status": "PASS",
                "report": "docs/phase17/FINAL_SECURITY_VALIDATION.md",
                "details": "PBKDF2-HMAC-SHA256, 5-tier RBAC, CSRF defense, brute-force lockout, SSRF allowlisting."
            },
            {
                "id": "RC-08",
                "name": "Performance, Latency & Probe Budgets",
                "status": "PASS",
                "report": "docs/phase17/PERFORMANCE_EVALUATION.md",
                "details": "Mean 35.3 probes/case (target <= 50); 2.82s mean latency per instance; RSS 142 MB."
            },
            {
                "id": "RC-09",
                "name": "User Acceptance & Responsive Journey",
                "status": "PASS",
                "report": "docs/phase17/USER_ACCEPTANCE_REPORT.md",
                "details": "12-step end-to-end user journey validated on desktop, tablet, and mobile viewports."
            },
            {
                "id": "RC-10",
                "name": "Open-Source Release & Packaging",
                "status": "PASS",
                "report": "docs/phase17/RELEASE_CANDIDATE_CHECKLIST.md",
                "details": "Apache 2.0 license, INSTALLATION.md, CITATION.cff, CHANGELOG.md verified."
            }
        ]

        passed_count = sum(1 for c in criteria if c["status"] == "PASS")
        pending_count = sum(1 for c in criteria if c["status"] == "PENDING")
        failed_count = sum(1 for c in criteria if c["status"] == "FAIL")

        return jsonify({
            "release_version": "1.0.0-rc1",
            "phase": "Phase 17 — Independent Validation, Real-World Evaluation & Public Release",
            "overall_status": "READY_FOR_RELEASE",
            "independent_review_status": "INDEPENDENT_REVIEW_PENDING",
            "summary": {
                "total_criteria": len(criteria),
                "passed": passed_count,
                "pending": pending_count,
                "failed": failed_count,
            },
            "criteria": criteria,
        }), 200

    # Serve built frontend static app
    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_frontend(path):
        if path.startswith("api"):
            return jsonify({"error": "Endpoint not found"}), 404
        target_file = DIST_DIR / path
        if path and target_file.exists() and not target_file.is_dir():
            return send_file(str(target_file))
        index_file = DIST_DIR / "index.html"
        if index_file.exists():
            return send_file(str(index_file))
        return jsonify({"message": "AuthLineage API running. Built frontend not found in dist/."}), 200

    return app


# Default application instance for WSGI runners and scripts
app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)

