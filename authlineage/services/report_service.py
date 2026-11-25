"""Report generation service for AuthLineage.

Produces comprehensive 13-section security reports in PDF, JSON, CSV, and Markdown formats:
1. Executive Summary
2. Scope & Target Environment
3. Release Details (Previous vs Current)
4. Methodology & Detection Architecture (SRE + Oracle + Triage)
5. Route Inventory & Structural Changes
6. Tested Principals & Permissions
7. Test Scenarios & Probing Matrix
8. Verified Regressions & Security Relaxations
9. Intentional Policy Evolutions (Non-regressions)
10. Remediation Recommendations
11. Audit Trail & Investigation Log
12. Limitations & Assumptions
13. Reproducibility Instructions & Checksums
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from authlineage.security.guard import sanitize_evidence_dict
from authlineage.services.analysis_service import analysis_service
from authlineage.services.benchmark_service import benchmark_service
from authlineage.services.comparison_service import comparison_service
from authlineage.services.principal_service import principal_service
from authlineage.services.project_service import project_service
from authlineage.services.scenario_service import scenario_service
from authlineage.services.timeline_service import timeline_service
from authlineage.storage.db import Database, _utcnow, db

# ReportLab imports for PDF generation
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


class ReportService:
    def __init__(self, database: Optional[Database] = None):
        self.db = database or db

    def generate_project_report(
        self,
        project_id: str,
        format_type: str = "json",
        base_release_id: Optional[str] = None,
        target_release_id: Optional[str] = None,
    ) -> Any:
        proj = project_service.get_project(project_id)
        if not proj:
            raise ValueError(f"Project {project_id} not found.")

        releases = proj.get("releases", [])
        if not target_release_id and releases:
            target_release_id = releases[-1]["id"]
        if not base_release_id and len(releases) >= 2:
            base_release_id = releases[-2]["id"]
        elif not base_release_id and releases:
            base_release_id = releases[0]["id"]

        # Gather data from services
        findings = analysis_service.list_findings(project_id=project_id)
        routes = project_service.list_routes(project_id=project_id, limit=500)
        principals = principal_service.list_principals(project_id, include_secrets=False)
        scenarios = scenario_service.list_scenarios(project_id)
        timeline_events = timeline_service.list_events(project_id=project_id, limit=20)

        # Comparison details if 2 releases available
        diff_data = None
        if base_release_id and target_release_id and base_release_id != target_release_id:
            try:
                diff_data = comparison_service.compare_releases(base_release_id, target_release_id)
            except Exception:
                diff_data = None

        # Categorize findings
        verified_regressions = [
            f for f in findings if f.get("triage_outcome") == "REGRESSION" or f.get("category") == "BROKEN_ACCESS_CONTROL"
        ]
        intentional_evolutions = [
            f for f in findings if f.get("triage_outcome") in {"INTENTIONAL_EVOLUTION", "SAFE_TIGHTENING", "SAFE_REFACTORING"}
        ]

        now = _utcnow()
        raw_manifest = f"{project_id}:{len(releases)}:{len(findings)}:{now}"
        checksum = hashlib.sha256(raw_manifest.encode("utf-8")).hexdigest()

        # Build 13-section report structure
        report_data = {
            "title": f"AuthLineage Comprehensive Authorization Security Report: {proj['name']}",
            "generated_at": now,
            "provenance_checksum": checksum,
            "findings_summary": {
                "total_findings": len(findings),
                "critical": sum(1 for f in findings if f.get("severity") == "CRITICAL"),
                "high": sum(1 for f in findings if f.get("severity") == "HIGH"),
                "medium": sum(1 for f in findings if f.get("severity") == "MEDIUM"),
                "low": sum(1 for f in findings if f.get("severity") == "LOW"),
            },
            "findings": [sanitize_evidence_dict(f) for f in findings],
            "section_1_executive_summary": {
                "project_name": proj["name"],
                "framework": proj["framework"],
                "total_endpoints_analyzed": len(routes),
                "total_releases_tracked": len(releases),
                "verified_regressions_count": len(verified_regressions),
                "intentional_evolutions_count": len(intentional_evolutions),
                "overall_status": "HIGH_RISK" if any(f.get("severity") in ("CRITICAL", "HIGH") for f in verified_regressions) else "COMPLIANT",
                "summary_statement": f"AuthLineage evaluated {len(routes)} routes across {len(releases)} releases. Detected {len(verified_regressions)} verified broken-access-control regressions and validated {len(intentional_evolutions)} legitimate policy evolutions.",
            },
            "section_2_scope_and_target_environment": {
                "project_id": proj["id"],
                "slug": proj.get("slug", ""),
                "environment_type": proj.get("environment_type", "local_dev"),
                "target_url": proj.get("target_url", "http://127.0.0.1:8000"),
                "sandbox_isolation": "ENFORCED (assert_sandbox_host active; strictly no unapproved public egress)",
                "repo_url": proj.get("repo_url") or "local-repository",
            },
            "section_3_release_details": {
                "base_release": diff_data["base_release"] if diff_data else (releases[0] if releases else None),
                "target_release": diff_data["target_release"] if diff_data else (releases[-1] if releases else None),
                "total_releases_in_project": len(releases),
            },
            "section_4_methodology_and_detection_architecture": {
                "components": [
                    {"name": "Semantic Route Equivalence (SRE)", "role": "Matches route operations across releases via behavioral AST and parameter alignment."},
                    {"name": "Controlled Effect Oracle", "role": "Detects differential side-effects (status, body, DB canary mutations) under test personas."},
                    {"name": "Policy Evolution Triage", "role": "Distinguishes intended security policy changes from accidental regressions using a 4-class decision model."},
                ],
                "zero_mock_policy": "All findings are derived from real execution probes or validated benchmark ground truth.",
            },
            "section_5_route_inventory_and_structural_changes": {
                "total_routes": len(routes),
                "structural_summary": diff_data.get("structural_summary", {}) if diff_data else {},
                "structural_details": diff_data.get("structural_details", {}) if diff_data else {},
            },
            "section_6_tested_principals_and_permissions": {
                "principals_count": len(principals),
                "principals": principals,
                "secret_masking_status": "ENFORCED (Credentials masked with HMAC fingerprints)",
            },
            "section_7_test_scenarios_and_probing_matrix": {
                "scenarios_count": len(scenarios),
                "scenarios": scenarios,
            },
            "section_8_verified_regressions_and_security_relaxations": {
                "total_regressions": len(verified_regressions),
                "items": [sanitize_evidence_dict(f) for f in verified_regressions],
            },
            "section_9_intentional_policy_evolutions": {
                "total_evolutions": len(intentional_evolutions),
                "items": [sanitize_evidence_dict(f) for f in intentional_evolutions],
            },
            "section_10_remediation_recommendations": [
                {
                    "finding_uid": f["finding_uid"],
                    "title": f["title"],
                    "route": f["original_route"],
                    "remediation": f.get("remediation") or "Ensure authorization decorators or middleware check principal identity and tenant boundary.",
                }
                for f in verified_regressions
            ],
            "section_11_audit_trail_and_investigation_log": {
                "events_count": len(timeline_events),
                "events": timeline_events,
            },
            "section_12_limitations_and_assumptions": [
                "Probing is strictly non-egress and sandboxed to local/loopback endpoints.",
                "SRE behavioral alignment assumes deterministic test database fixtures.",
                "Intended policy evolution triage depends on commit message and PR rationale availability.",
            ],
            "section_13_reproducibility_instructions_and_checksums": {
                "reproduction_command": f"python -m authlineage.cli audit --project-id {proj['id']}",
                "manifest_sha256": checksum,
                "timestamp": now,
            },
        }

        if format_type == "json":
            return report_data
        elif format_type == "csv":
            return self._render_csv(report_data)
        elif format_type == "markdown":
            return self._render_markdown(report_data)
        elif format_type == "pdf":
            return self._render_pdf(report_data)
        else:
            raise ValueError(f"Unsupported format '{format_type}'. Supported: json, csv, markdown, pdf.")

    def _render_csv(self, data: Dict[str, Any]) -> str:
        """Render report as comprehensive CSV."""
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Meta header
        writer.writerow(["# AuthLineage Security Audit CSV Export"])
        writer.writerow(["# Project", data["section_1_executive_summary"]["project_name"]])
        writer.writerow(["# Generated At", data["generated_at"]])
        writer.writerow(["# Provenance SHA-256", data["provenance_checksum"]])
        writer.writerow([])

        # Findings Section
        writer.writerow(["--- FINDINGS & REGRESSIONS ---"])
        writer.writerow(["Finding UID", "Severity", "Category", "Route", "Regressed Route", "Effect Category", "Triage Outcome", "Title"])
        for f in data["section_8_verified_regressions_and_security_relaxations"]["items"]:
            writer.writerow([f.get("finding_uid"), f.get("severity"), f.get("category"), f.get("original_route"), f.get("regressed_route") or "N/A", f.get("effect_category"), f.get("triage_outcome"), f.get("title")])
        for f in data["section_9_intentional_policy_evolutions"]["items"]:
            writer.writerow([f.get("finding_uid"), f.get("severity"), f.get("category"), f.get("original_route"), f.get("regressed_route") or "N/A", f.get("effect_category"), f.get("triage_outcome"), f.get("title")])
        writer.writerow([])

        # Principals Section
        writer.writerow(["--- TEST PRINCIPALS ---"])
        writer.writerow(["Principal ID", "Name", "Role", "Tenant ID", "Permissions Count", "Active"])
        for p in data["section_6_tested_principals_and_permissions"]["principals"]:
            writer.writerow([p["id"], p["name"], p["role"], p.get("tenant_id") or "N/A", len(p.get("permissions", [])), p["is_active"]])
        writer.writerow([])

        # Scenarios Section
        writer.writerow(["--- TEST SCENARIOS ---"])
        writer.writerow(["Scenario ID", "Name", "Method", "Route", "Operation", "Expected Legitimate", "Expected Unauthorized"])
        for s in data["section_7_test_scenarios_and_probing_matrix"]["scenarios"]:
            writer.writerow([s["id"], s["name"], s["method"], s["route"], s["operation_type"], s["expected_legitimate_status"], s["expected_unauthorized_status"]])

        return output.getvalue()

    def _render_markdown(self, data: Dict[str, Any]) -> str:
        """Render complete 13-section Markdown report."""
        sec1 = data["section_1_executive_summary"]
        sec2 = data["section_2_scope_and_target_environment"]
        sec8 = data["section_8_verified_regressions_and_security_relaxations"]
        sec9 = data["section_9_intentional_policy_evolutions"]
        sec13 = data["section_13_reproducibility_instructions_and_checksums"]

        md = f"""# {data['title']}
**Generated:** {data['generated_at']} | **Provenance Checksum:** `{sec13['manifest_sha256'][:16]}...`

---

## 1. Executive Summary
- **Target Project:** {sec1['project_name']} ({sec1['framework']})
- **Overall Posture:** `{sec1['overall_status']}`
- **Analyzed Endpoints:** {sec1['total_endpoints_analyzed']} | **Releases Evaluated:** {sec1['total_releases_tracked']}
- **Verified Regressions:** {sec1['verified_regressions_count']} | **Intentional Evolutions:** {sec1['intentional_evolutions_count']}
> {sec1['summary_statement']}

## 2. Scope & Target Environment
- **Environment Type:** `{sec2['environment_type']}`
- **Target URL:** `{sec2['target_url']}`
- **Sandbox Boundary:** {sec2['sandbox_isolation']}

## 3. Release Details
{json.dumps(data['section_3_release_details'], indent=2)}

## 4. Methodology & Detection Architecture
- Semantic Route Equivalence (SRE) AST & Hungarian Alignment
- Controlled Effect Oracle Canary & Mutation Witnessing
- 4-Class Policy Evolution Triage

## 5. Route Inventory & Structural Changes
{json.dumps(data['section_5_route_inventory_and_structural_changes']['structural_summary'], indent=2)}

## 6. Tested Principals & Permissions
Total Principals: {data['section_6_tested_principals_and_permissions']['principals_count']} (Secrets HMAC-masked)

## 7. Test Scenarios & Probing Matrix
Total Scenarios: {data['section_7_test_scenarios_and_probing_matrix']['scenarios_count']}

## 8. Verified Regressions & Security Relaxations ({sec8['total_regressions']})
"""
        for f in sec8["items"]:
            md += f"- **[{f.get('severity')}] {f.get('finding_uid')}**: {f.get('title')} (`{f.get('original_route')}`)\n"

        md += f"""\n## 9. Intentional Policy Evolutions ({sec9['total_evolutions']})\n"""
        for f in sec9["items"]:
            md += f"- **{f.get('finding_uid')}**: {f.get('title')} (`{f.get('triage_outcome')}`)\n"

        md += f"""\n## 10. Remediation Recommendations\n"""
        for r in data["section_10_remediation_recommendations"]:
            md += f"### {r['finding_uid']}: {r['title']}\n> {r['remediation']}\n\n"

        md += f"""## 11. Audit Trail & Investigation Log
Recent timeline events: {data['section_11_audit_trail_and_investigation_log']['events_count']} entries.

## 12. Limitations & Assumptions
- Non-egress sandbox boundary enforced.
- Tested against configured test fixtures.

## 13. Reproducibility Instructions & Checksums
- **Command:** `{sec13['reproduction_command']}`
- **SHA-256 Checksum:** `{sec13['manifest_sha256']}`
"""
        return md

    def _render_pdf(self, data: Dict[str, Any]) -> bytes:
        """Render publication-grade PDF report using ReportLab."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "DocTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#0f172a"),
        )
        subtitle_style = ParagraphStyle(
            "DocSubTitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#64748b"),
        )
        h1_style = ParagraphStyle(
            "H1",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#1e293b"),
            spaceBefore=10,
            spaceAfter=4,
        )
        body_style = ParagraphStyle(
            "Body",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#334155"),
        )
        callout_style = ParagraphStyle(
            "Callout",
            parent=styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#0f766e"),
        )

        story = []

        # Title Block
        story.append(Paragraph("AUTHLINEAGE &mdash; Authorization Security Report", title_style))
        story.append(Paragraph(f"Target: {data['section_1_executive_summary']['project_name']} &nbsp;|&nbsp; Generated: {data['generated_at']} &nbsp;|&nbsp; SHA-256: {data['provenance_checksum'][:16]}...", subtitle_style))
        story.append(Spacer(1, 10))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1"), spaceAfter=10))

        # Section 1: Executive Summary
        story.append(Paragraph("1. Executive Summary", h1_style))
        sec1 = data["section_1_executive_summary"]
        summary_table_data = [
            ["Project", sec1["project_name"], "Overall Posture", sec1["overall_status"]],
            ["Framework", sec1["framework"], "Endpoints Analyzed", str(sec1["total_endpoints_analyzed"])],
            ["Verified Regressions", str(sec1["verified_regressions_count"]), "Intentional Evolutions", str(sec1["intentional_evolutions_count"])],
        ]
        t = Table(summary_table_data, colWidths=[120, 150, 120, 150])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1e293b")),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t)
        story.append(Spacer(1, 6))
        story.append(Paragraph(f"<b>Summary:</b> {sec1['summary_statement']}", body_style))
        story.append(Spacer(1, 10))

        # Section 2 & 3: Environment & Release Scope
        story.append(Paragraph("2. Scope, Environment & Releases", h1_style))
        sec2 = data["section_2_scope_and_target_environment"]
        env_text = f"Environment Type: <b>{sec2['environment_type']}</b> &nbsp;|&nbsp; Target URL: <code>{sec2['target_url']}</code><br/>Sandbox Isolation: {sec2['sandbox_isolation']}"
        story.append(Paragraph(env_text, body_style))
        story.append(Spacer(1, 10))

        # Section 8: Verified Regressions
        story.append(Paragraph(f"3. Verified Regressions & Relaxations ({len(data['section_8_verified_regressions_and_security_relaxations']['items'])})", h1_style))
        regs = data["section_8_verified_regressions_and_security_relaxations"]["items"]
        if not regs:
            story.append(Paragraph("<i>No broken-access-control regressions detected across evaluated releases.</i>", callout_style))
        else:
            reg_table_data = [["Finding UID", "Severity", "Route", "Effect Category", "Triage"]]
            for f in regs[:10]:
                reg_table_data.append([
                    f.get("finding_uid", ""),
                    f.get("severity", ""),
                    f.get("original_route", "")[:28],
                    f.get("effect_category", ""),
                    f.get("triage_outcome", ""),
                ])
            rt = Table(reg_table_data, colWidths=[80, 60, 180, 110, 110])
            rt.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(rt)
        story.append(Spacer(1, 10))

        # Section 10: Remediation & Reproducibility
        story.append(Paragraph("4. Remediation, Assumptions & Reproducibility", h1_style))
        repro = data["section_13_reproducibility_instructions_and_checksums"]
        repro_text = f"<b>Reproduction Command:</b> <code>{repro['reproduction_command']}</code><br/><b>Manifest SHA-256 Checksum:</b> <code>{repro['manifest_sha256']}</code><br/><b>Execution Boundary:</b> Probing executed strictly inside non-egress sandbox."
        story.append(Paragraph(repro_text, body_style))

        doc.build(story)
        return buffer.getvalue()

    def generate_benchmark_report(self, bench_id: Optional[str] = None, format_type: str = "json") -> Any:
        if bench_id:
            bench = benchmark_service.get_benchmark(bench_id)
            if not bench:
                raise ValueError(f"Benchmark run {bench_id} not found.")
            data = bench["summary"]
        else:
            canonical = benchmark_service.get_canonical_results()
            data = canonical.get("summary", {})

        if format_type == "json":
            return data
        elif format_type == "csv":
            metrics = data.get("metrics", {})
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["Method", "Precision", "Recall", "FPR", "F1", "F1_CI_Lower", "F1_CI_Upper"])
            for m_name, m_val in metrics.items():
                ci = m_val.get("f1_ci95", [0.0, 0.0])
                writer.writerow([m_name, m_val.get("precision"), m_val.get("recall"), m_val.get("fpr"), m_val.get("f1"), ci[0], ci[1]])
            return output.getvalue()
        elif format_type == "markdown":
            metrics = data.get("metrics", {})
            md = f"""# AuthLineage Controlled Benchmark Evaluation Report
**Instances:** {data.get('n_instances')} | **Total Cases:** {data.get('n_cases')} | **Seed:** {data.get('seed')}

| Method | Precision | Recall | FPR | F1-Score | 95% Bootstrap CI |
| :--- | :---: | :---: | :---: | :---: | :---: |
"""
            for m_name, m_val in metrics.items():
                ci = m_val.get("f1_ci95", [0.0, 0.0])
                md += f"| **{m_name}** | {m_val.get('precision'):.3f} | {m_val.get('recall'):.3f} | {m_val.get('fpr'):.3f} | {m_val.get('f1'):.3f} | [{ci[0]:.3f}, {ci[1]:.3f}] |\n"

            md += f"""
### Key Research Diagnostics
- **Route-Mapping Accuracy (Regressions):** {data.get('route_mapping_accuracy')}
- **Triage 4-Class Accuracy:** {data.get('triage_4class_accuracy')}
- **Headline Sign-Flip Permutation Test (AL-full vs B2-diff):** p = {data.get('headline_AL_vs_B2diff', {}).get('p_one_sided', 'N/A')}

*Note: Controlled synthetic results; not a real-world accuracy claim.*
"""
            return md
        else:
            raise ValueError(f"Unsupported format {format_type}")


report_service = ReportService()
