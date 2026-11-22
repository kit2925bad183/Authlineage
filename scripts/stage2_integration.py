#!/usr/bin/env python3
"""Stage 2 integration run: drive M1 (release manager) and the M9 adapters against the REAL
MLflow and Wagtail containers, and record what actually happened.

For each app it: builds the vulnerable+fixed releases, starts them, extracts routes, creates two
principals, logs them in, and (MLflow) snapshots/restores the DB to measure restore time. Every
outcome comes from executed calls; nothing is assumed. Results -> experiments/logs/stage2/results.json

This is an engineering integration check (does the plumbing work), NOT a security experiment: it does
not yet attempt cross-user access. That is the oracle (Stage 3).
"""
from __future__ import annotations

import json
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from authlineage.adapters.django_wagtail import DjangoWagtailAdapter  # noqa: E402
from authlineage.adapters.flask_mlflow import FlaskMlflowAdapter  # noqa: E402
from authlineage.core.models import Release  # noqa: E402
from authlineage.releases.manager import ReleaseManager  # noqa: E402

LOGS = ROOT / "experiments" / "logs" / "stage2"
WHEELHOUSE = (ROOT / ".." / "work" / "wheelhouse").resolve()
REPOS = (ROOT / ".." / "work" / "repos").resolve()
TOOL_COMMIT = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                             capture_output=True, text=True).stdout.strip()

SUBJECTS = [
    {"app": "mlflow", "framework": "flask", "repo": "https://github.com/mlflow/mlflow",
     "repo_dir": "mlflow.git", "recipe": "docker/recipes/mlflow", "port": 5000, "health": "/health",
     "fixed_commit": "005b959cacda05d1423356cfcbd9ebeda8ff96a7",
     "db_path": "/data/mlflow.db", "adapter": "flask",
     "run_env": {"MLFLOW_FLASK_SERVER_SECRET_KEY": "authlineage-sandbox-test-only",
                 "MLFLOW_SERVER_ENABLE_JOB_EXECUTION": "false"},
     "releases": [("3.10.1", "v3.10.1", "vulnerable"), ("3.11.1", "v3.11.1", "fixed")],
     "expect_route_substring": "logged-models"},
    {"app": "wagtail", "framework": "django", "repo": "https://github.com/wagtail/wagtail",
     "repo_dir": "wagtail.git", "recipe": "docker/recipes/wagtail", "port": 8000, "health": "/admin/login/",
     "fixed_commit": "01fd3477365a193e6a8270311defb76e890d2719",
     "db_path": "/site/db.sqlite3", "adapter": "django",
     "run_env": {}, "releases": [("6.3.5", "v6.3.5", "vulnerable"), ("6.3.6", "v6.3.6", "fixed")],
     "expect_route_substring": "/admin/"},
]


def run_subject(s: dict) -> list[dict]:
    rm = ReleaseManager(REPOS / s["repo_dir"])
    adapter = FlaskMlflowAdapter() if s["adapter"] == "flask" else DjangoWagtailAdapter()
    records = []
    for version, tag, role in s["releases"]:
        d = LOGS / s["app"] / version
        d.mkdir(parents=True, exist_ok=True)
        rec = {"app": s["app"], "framework": s["framework"], "version": version, "tag": tag, "role": role,
               "adapter": adapter.name, "built": False, "tag_role_consistent": None, "started": False,
               "n_routes": None, "expected_route_present": None, "principals_created": 0,
               "logins_ok": 0, "restore_seconds": None, "error": None,
               "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        sb = None
        try:
            # 1) git classification must agree with the declared role
            is_fixed = rm.tag_contains_commit(tag, s["fixed_commit"])
            rec["tag_role_consistent"] = (is_fixed == (role == "fixed"))
            # 2) build offline from the wheelhouse
            image_tag = f"authlineage/{s['app']}:{version}"
            image_id = rm.build(ROOT / s["recipe"], version, WHEELHOUSE, image_tag)
            rec["built"] = True
            rel = Release(app=s["app"], framework=s["framework"], version=version, tag=tag, role=role,
                          repo=s["repo"], image_tag=image_tag, image_id=image_id, port=s["port"],
                          health_path=s["health"], run_env=s["run_env"])
            # 3) start + health
            sb = rm.start(rel, timeout_s=180)
            rec["started"] = True
            assert adapter.health_ok(sb)
            # 4) routes
            routes = adapter.extract_routes(sb)
            (d / "routes.json").write_text(json.dumps([r.model_dump() for r in routes], indent=1))
            rec["n_routes"] = len(routes)
            rec["expected_route_present"] = any(s["expect_route_substring"] in r.path_template for r in routes)
            # 5) two principals + login
            for label in ("owner", "other-user"):
                p = adapter.create_principal(sb, label)
                rec["principals_created"] += 1
                adapter.login(sb, p)
                rec["logins_ok"] += 1
            # 6) snapshot/restore (measures restore time)
            snap = rm.snapshot_db(sb, s["db_path"], d)
            rec["restore_seconds"] = round(rm.restore_db(sb, snap, s["db_path"]), 3)
            (d / "run.log").write_text(rm.logs(sb))
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"
            (d / "error.log").write_text(traceback.format_exc())
        finally:
            if sb is not None:
                rm.stop(sb)
        records.append(rec)
        print(f"{s['app']} {version} ({role}): built={rec['built']} started={rec['started']} "
              f"routes={rec['n_routes']} principals={rec['principals_created']} logins={rec['logins_ok']} "
              f"restore_s={rec['restore_seconds']} err={rec['error']}", flush=True)
    return records


def main() -> int:
    LOGS.mkdir(parents=True, exist_ok=True)
    only = sys.argv[1].split(",") if len(sys.argv) > 1 else None
    results = []
    for s in SUBJECTS:
        if only and s["app"] not in only:
            continue
        results += run_subject(s)
    (LOGS / "results.json").write_text(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
