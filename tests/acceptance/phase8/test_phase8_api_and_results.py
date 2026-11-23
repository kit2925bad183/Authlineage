"""Acceptance tests for Phase 8 REST APIs, metrics endpoints, figures, and exports."""
import pytest
from authlineage.api.app import create_app


@pytest.fixture
def client():
    app = create_app({"TESTING": True})
    with app.test_client() as client:
        yield client


def test_list_experiments_api(client):
    res = client.get("/api/v1/experiments")
    assert res.status_code == 200
    data = res.get_json()
    assert "experiments" in data
    assert "count" in data
    assert data["count"] >= 1
    exp = data["experiments"][0]
    assert "experiment_id" in exp
    assert exp["n_instances"] == 30
    assert exp["total_cases"] == 210


def test_latest_experiment_summary_api(client):
    res = client.get("/api/v1/experiments/latest")
    assert res.status_code == 200
    data = res.get_json()
    assert "experiment_id" in data
    assert "detection_metrics" in data
    assert "statistical_comparison_headline" in data
    assert "hypotheses" in data
    assert data["hypotheses"]["H1_full_vs_ablations"]["status"] == "SUPPORTED"
    assert data["hypotheses"]["H5_reproducibility"]["status"] == "SUPPORTED"


def test_experiment_metrics_json_and_csv(client):
    # JSON format
    res_json = client.get("/api/v1/experiments/latest/metrics")
    assert res_json.status_code == 200
    m_json = res_json.get_json()
    assert "detection_metrics" in m_json
    assert "authlineage_full" in m_json["detection_metrics"]
    assert m_json["detection_metrics"]["authlineage_full"]["f1"] == 1.0

    # CSV format
    res_csv = client.get("/api/v1/experiments/latest/metrics?format=csv")
    assert res_csv.status_code == 200
    assert "text/csv" in res_csv.content_type
    csv_text = res_csv.data.decode("utf-8")
    assert "method,precision,recall,specificity,fpr,f1" in csv_text
    assert "authlineage_full" in csv_text


def test_experiment_methods_comparison_api(client):
    res = client.get("/api/v1/experiments/latest/methods")
    assert res.status_code == 200
    data = res.get_json()
    assert "methods" in data
    assert "authlineage_full" in data["methods"]
    assert "poc_replay" in data["methods"]
    assert "strongest_baseline" in data


def test_experiment_statistics_api(client):
    res = client.get("/api/v1/experiments/latest/statistics")
    assert res.status_code == 200
    data = res.get_json()
    assert "headline_comparison" in data
    assert "p_one_sided" in data["headline_comparison"]
    assert data["headline_comparison"]["p_one_sided"] < 0.05
    assert "hypotheses" in data


def test_experiment_cases_pagination_and_filters(client):
    # All cases
    res = client.get("/api/v1/experiments/latest/cases?limit=10&offset=0")
    assert res.status_code == 200
    data = res.get_json()
    assert data["total_cases"] == 210
    assert len(data["cases"]) == 10

    # Filter by category
    res_cat = client.get("/api/v1/experiments/latest/cases?category=REG_direct")
    assert res_cat.status_code == 200
    data_cat = res_cat.get_json()
    assert all(c["category"] == "REG_direct" for c in data_cat["cases"])

    # Filter by regression status
    res_reg = client.get("/api/v1/experiments/latest/cases?is_regression=true")
    assert res_reg.status_code == 200
    data_reg = res_reg.get_json()
    assert all(c["gt_regression"] is True for c in data_reg["cases"])


def test_experiment_figure_retrieval(client):
    res = client.get("/api/v1/experiments/latest/figures/detection_performance.png")
    assert res.status_code == 200
    assert "image/png" in res.content_type
    assert len(res.data) > 1000

    # Prevent path traversal
    res_traversal = client.get("/api/v1/experiments/latest/figures/../../etc/passwd")
    assert res_traversal.status_code in (404, 400)


def test_unknown_experiment_404(client):
    res = client.get("/api/v1/experiments/non_existent_exp_9999")
    assert res.status_code == 404

