"""Acceptance tests for Phase 13 Security Report Generator (13 Sections & Multi-Format)."""
import pytest
from authlineage.services.project_service import project_service
from authlineage.services.report_service import report_service


@pytest.fixture
def sample_project():
    proj = project_service.create_project({
        "name": "Audit Sample App",
        "framework": "Flask",
        "environment_type": "isolated_test",
        "target_url": "http://127.0.0.1:8000",
    })
    project_service.create_release(proj["id"], {
        "version": "1.0.0",
        "tag": "v1.0.0",
        "role": "baseline",
    })
    project_service.create_release(proj["id"], {
        "version": "1.1.0",
        "tag": "v1.1.0",
        "role": "candidate",
    })
    return proj


def test_thirteen_section_report_generation(sample_project):
    pid = sample_project["id"]

    # 1. JSON Report — Verify all 13 required sections
    json_rep = report_service.generate_project_report(pid, format_type="json")
    
    assert "section_1_executive_summary" in json_rep
    assert "section_2_scope_and_target_environment" in json_rep
    assert "section_3_release_details" in json_rep
    assert "section_4_methodology_and_detection_architecture" in json_rep
    assert "section_5_route_inventory_and_structural_changes" in json_rep
    assert "section_6_tested_principals_and_permissions" in json_rep
    assert "section_7_test_scenarios_and_probing_matrix" in json_rep
    assert "section_8_verified_regressions_and_security_relaxations" in json_rep
    assert "section_9_intentional_policy_evolutions" in json_rep
    assert "section_10_remediation_recommendations" in json_rep
    assert "section_11_audit_trail_and_investigation_log" in json_rep
    assert "section_12_limitations_and_assumptions" in json_rep
    assert "section_13_reproducibility_instructions_and_checksums" in json_rep

    assert json_rep["section_2_scope_and_target_environment"]["environment_type"] == "isolated_test"
    assert "provenance_checksum" in json_rep
    assert len(json_rep["section_13_reproducibility_instructions_and_checksums"]["manifest_sha256"]) == 64

    # 2. CSV Report — Verify presence of key headers
    csv_rep = report_service.generate_project_report(pid, format_type="csv")
    assert isinstance(csv_rep, str)
    assert "# AuthLineage Security Audit CSV Export" in csv_rep
    assert "--- FINDINGS & REGRESSIONS ---" in csv_rep
    assert "--- TEST PRINCIPALS ---" in csv_rep
    assert "--- TEST SCENARIOS ---" in csv_rep

    # 3. Markdown Report — Verify markdown rendering
    md_rep = report_service.generate_project_report(pid, format_type="markdown")
    assert isinstance(md_rep, str)
    assert "# AuthLineage Comprehensive Authorization Security Report" in md_rep
    assert "## 1. Executive Summary" in md_rep
    assert "## 13. Reproducibility Instructions & Checksums" in md_rep

    # 4. PDF Report — Verify binary PDF structure
    pdf_bytes = report_service.generate_project_report(pid, format_type="pdf")
    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000  # Non-trivial PDF generated

