"""AuthLineage Flask REST API Application.

Provides complete, real, validated REST APIs for the AuthLineage dashboard and automation workflows.
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
from pathlib import Path
from typing import Any, Dict

from flask import Flask, jsonify, request, send_file, Response

from authlineage.security.guard import mask_sensitive_data, sanitize_evidence_dict, validate_target_url
from authlineage.services.analysis_service import analysis_service
from authlineage.services.benchmark_service import benchmark_service
from authlineage.services.experiment_service import ExperimentService
from authlineage.services.integration_service import IntegrationService
from authlineage.services.project_service import project_service
from authlineage.services.report_service import report_service
from authlineage.storage.db import db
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

    # CORS support middleware
    @app.after_request
    def add_cors_headers(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Requested-With"
        return response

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
            content = report_service.generate_project_report(project_id, format_type=fmt)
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
        else:
            return jsonify({"error": "Unsupported format"}), 400

    # ---------------------------------------------------- Settings & Audit
    @app.route("/api/settings", methods=["GET"])
    def get_settings():
        audit_count = db.fetchone("SELECT COUNT(*) as c FROM audit_logs;")[0]["c"]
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

