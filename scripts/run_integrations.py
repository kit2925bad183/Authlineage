#!/usr/bin/env python3
"""AuthLineage Real-World Application Integration Runner CLI (Phase 9 §19)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from authlineage.integrations.runner import IntegrationRunner
from docker.scripts.check_docker import check_docker_status


def main() -> int:
    parser = argparse.ArgumentParser(description="AuthLineage Real Application Integration Runner")
    parser.add_argument(
        "-o", "--output-dir",
        default=str(PROJECT_ROOT / "experiments" / "integrations"),
        help="Directory to save integration reports and observations",
    )
    parser.add_argument(
        "--app",
        choices=["flask", "django", "mlflow", "wagtail", "all"],
        default="all",
        help="Target application integration suite to execute",
    )
    parser.add_argument(
        "--check-docker",
        action="store_true",
        help="Check Docker availability and exit",
    )

    args = parser.parse_args()

    if args.check_docker:
        status = check_docker_status()
        print(json.dumps(status, indent=2))
        return 0 if status["daemon_running"] else 1

    runner = IntegrationRunner(output_dir=args.output_dir)

    print("=================================================================")
    print("      AUTHLINEAGE — REAL-WORLD INTEGRATION RUNNER               ")
    print("=================================================================")
    print(f"Output directory : {args.output_dir}")
    print(f"Target app       : {args.app}")
    print(f"Docker status    : {'ONLINE' if runner.docker_status['daemon_running'] else 'OFFLINE (BLOCKED_BY_ENVIRONMENT)'}")
    print("-----------------------------------------------------------------")

    if args.app == "flask":
        res = runner.run_flask_integration()
        print(f"Flask integration: {res['passed_tests']}/{res['total_tests']} passed (status: {res['status']})")
    elif args.app == "django":
        res = runner.run_django_integration()
        print(f"Django integration: {res['passed_tests']}/{res['total_tests']} passed (status: {res['status']})")
    elif args.app == "mlflow":
        res = runner.run_mlflow_integration()
        print(f"MLflow integration: {res['passed_tests']}/{res['total_tests']} passed, {res['blocked_tests']} blocked (status: {res['status']})")
    elif args.app == "wagtail":
        res = runner.run_wagtail_integration()
        print(f"Wagtail integration: {res['passed_tests']}/{res['total_tests']} passed, {res['blocked_tests']} blocked (status: {res['status']})")
    else:
        matrix = runner.run_all_integrations()
        print(f"Totals across all integrations:")
        print(f"  Passed : {matrix['totals']['passed_tests']}")
        print(f"  Blocked: {matrix['totals']['blocked_tests']}")
        print(f"  Failed : {matrix['totals']['failed_tests']}")
        print("Integration reports successfully generated.")

    print("=================================================================")
    return 0


if __name__ == "__main__":
    sys.exit(main())

