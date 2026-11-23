"""Experiment management and retrieval service (Phase 8).

Provides structured access to:
  - Canonical & historical controlled experiment summaries
  - Binary detection metrics, route-mapping metrics, 4-class triage metrics
  - Cluster bootstrap confidence intervals and sign-flip permutation tests
  - Per-case audit traces and observations
  - Publication-quality figure retrieval
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent.parent
EXP_BASE_DIR = ROOT / "experiments" / "results" / "controlled"


class ExperimentService:
    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = base_dir or EXP_BASE_DIR

    def list_experiments(self) -> List[Dict[str, Any]]:
        """Lists available experiment result sets."""
        experiments = []
        summary_path = self.base_dir / "summary.json"
        manifest_path = self.base_dir / "reproducibility_manifest.json"

        if summary_path.exists():
            try:
                summary = json.loads(summary_path.read_text(encoding="utf-8"))
                exp_id = summary.get("experiment_id", "EXP-CONTROLLED-DEFAULT")
                manifest = {}
                if manifest_path.exists():
                    try:
                        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                    except Exception:
                        pass

                experiments.append({
                    "experiment_id": exp_id,
                    "dataset": "Controlled Multi-Tenant Benchmark (7 Categories)",
                    "n_instances": summary.get("n_instances", 30),
                    "total_cases": summary.get("n_cases", 210),
                    "master_seed": summary.get("seed", 20261121),
                    "status": "COMPLETED",
                    "methods_count": len(summary.get("methods_evaluated", [])),
                    "git_commit": manifest.get("git_commit", "unknown"),
                    "generated_at": manifest.get("generated_at_utc", summary.get("generated_at")),
                })
            except Exception:
                pass

        return experiments

    def get_latest_experiment(self) -> Optional[Dict[str, Any]]:
        """Returns the summary for the latest/canonical experiment."""
        summary_path = self.base_dir / "summary.json"
        if not summary_path.exists():
            return None
        return json.loads(summary_path.read_text(encoding="utf-8"))

    def get_experiment_summary(self, exp_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves summary for an experiment ID."""
        summary = self.get_latest_experiment()
        if not summary:
            return None
        # Allow 'latest' or matching experiment_id
        if exp_id in ("latest", "default") or summary.get("experiment_id") == exp_id:
            return summary
        return None

    def get_metrics(self, exp_id: str, format_type: str = "json") -> Any:
        """Retrieves metrics by method in JSON or CSV format."""
        summary = self.get_experiment_summary(exp_id)
        if not summary:
            return None

        metrics = summary.get("detection_metrics", {})
        if format_type.lower() == "csv":
            csv_path = self.base_dir / "metrics_by_method.csv"
            if csv_path.exists():
                return csv_path.read_text(encoding="utf-8")
            # Fallback generate CSV in-memory
            output = io.StringIO()
            w = csv.writer(output)
            w.writerow(["method", "precision", "recall", "specificity", "fpr", "f1", "accuracy", "balanced_accuracy"])
            for m_name, m in metrics.items():
                w.writerow([m_name, m.get("precision"), m.get("recall"), m.get("specificity"), m.get("fpr"), m.get("f1"), m.get("accuracy"), m.get("balanced_accuracy")])
            return output.getvalue()

        return {
            "experiment_id": summary.get("experiment_id"),
            "detection_metrics": metrics,
            "route_mapping_metrics": summary.get("route_mapping_metrics", {}),
            "triage_metrics": summary.get("triage_metrics", {}),
            "fpr_on_intended": summary.get("fpr_on_intended_by_method", {}),
        }

    def get_methods_comparison(self, exp_id: str) -> Optional[Dict[str, Any]]:
        """Returns side-by-side comparison across all 7 evaluation methods."""
        summary = self.get_experiment_summary(exp_id)
        if not summary:
            return None

        detection = summary.get("detection_metrics", {})
        route = summary.get("route_mapping_metrics", {})
        triage = summary.get("triage_metrics", {})
        fpr_int = summary.get("fpr_on_intended_by_method", {})

        methods_data = {}
        for m_name in summary.get("methods_evaluated", detection.keys()):
            methods_data[m_name] = {
                "detection": detection.get(m_name, {}),
                "route_mapping": route.get(m_name, {}),
                "triage": triage.get(m_name, {}),
                "fpr_on_intended": fpr_int.get(m_name, 0.0),
            }

        return {
            "experiment_id": summary.get("experiment_id"),
            "methods": methods_data,
            "strongest_baseline": summary.get("strongest_baseline", {}),
        }

    def get_statistics(self, exp_id: str) -> Optional[Dict[str, Any]]:
        """Returns statistical test results (cluster bootstrap, sign-flip permutation, hypotheses)."""
        summary = self.get_experiment_summary(exp_id)
        if not summary:
            return None

        stat_path = self.base_dir / "statistical_tests.json"
        stat_data = {}
        if stat_path.exists():
            try:
                stat_data = json.loads(stat_path.read_text(encoding="utf-8"))
            except Exception:
                pass

        return {
            "experiment_id": summary.get("experiment_id"),
            "headline_comparison": summary.get("statistical_comparison_headline", stat_data.get("headline_comparison", {})),
            "strongest_baseline": summary.get("strongest_baseline", stat_data.get("strongest_baseline", {})),
            "hypotheses": summary.get("hypotheses", stat_data.get("hypotheses", {})),
            "bootstrap_B": summary.get("bootstrap_B", 10000),
            "permutation_P": summary.get("permutation_P", 100000),
            "cluster_seed": summary.get("seed", 20261121),
            "statistical_limitations": [
                "Cluster bootstrap assumes exchangeability across instance seeds.",
                "Controlled semi-synthetic benchmark instances are constructed with known labels.",
                "Real-world generalization requires natural human-annotated corpus validation.",
            ],
        }

    def get_cases(
        self,
        exp_id: str,
        category: Optional[str] = None,
        method: Optional[str] = None,
        is_regression: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Optional[Dict[str, Any]]:
        """Returns filtered per-case results with pagination."""
        per_case_path = self.base_dir / "per_case.json"
        if not per_case_path.exists():
            return None

        cases = json.loads(per_case_path.read_text(encoding="utf-8"))

        if category:
            cases = [c for c in cases if c.get("category") == category]
        if is_regression is not None:
            cases = [c for c in cases if c.get("gt_regression") == is_regression]
        if method and cases:
            # Filter or project method
            pass

        total = len(cases)
        paginated = cases[offset : offset + limit]

        return {
            "total_cases": total,
            "limit": limit,
            "offset": offset,
            "cases": paginated,
        }

    def get_figure_path(self, exp_id: str, figure_name: str) -> Optional[Path]:
        """Resolves safely to a generated figure file."""
        fig_dir = self.base_dir / "figures"
        # Validate figure_name against allowed list to prevent path traversal
        allowed_figures = {
            "detection_performance.png": "detection_performance.png",
            "intended_change_fpr.png": "intended_change_fpr.png",
            "confusion_matrix_full.png": "confusion_matrix_full.png",
            "detection_bars.png": "detection_bars.png",
            "fpr_intended.png": "fpr_intended.png",
        }
        if figure_name not in allowed_figures:
            return None

        target = fig_dir / allowed_figures[figure_name]
        if target.exists() and target.is_file():
            return target
        return None

