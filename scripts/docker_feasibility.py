#!/usr/bin/env python3
"""Gate G2: build and start each planned release in Docker, record everything, clean up.

Records per release: app, repo, tag, version, role, build command, build exit/duration/image id,
startup success, health-check latency, failure reason, log paths. Also tests that the sandbox
network blocks outbound traffic. Results: experiments/logs/docker_feasibility/results.json
"""
from __future__ import annotations
import json, os, subprocess, sys, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "experiments/logs/docker_feasibility"


def sh(cmd: list[str], timeout: int | None = None, env: dict | None = None) -> tuple[int, str, float]:
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
        return p.returncode, p.stdout + p.stderr, time.monotonic() - t0
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        return 124, out + "\nTIMEOUT", time.monotonic() - t0


def ensure_network(name: str) -> None:
    rc, out, _ = sh(["docker", "network", "inspect", name])
    if rc != 0:
        sh(["docker", "network", "create", "--internal", name])


def http_ok(url: str) -> bool:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never via a proxy
    try:
        with opener.open(url, timeout=3) as r:
            return 200 <= r.status < 400
    except Exception:
        return False


def main(plan_path: str) -> int:
    plan = yaml.safe_load(open(plan_path))
    ensure_network(plan["network"])
    results = []
    only = os.environ.get("G2_ONLY")  # optional: comma-separated app names
    prev = LOGS / "results.json"
    results = [r for r in json.loads(prev.read_text())] if (only and prev.exists()) else []
    if only:
        results = [r for r in results if r["app"] not in only.split(",")]
    for s in plan["subjects"]:
        if only and s["app"] not in only.split(","):
            continue
        for rel in s["releases"]:
            tag = f"authlineage/{s['app']}:{rel['version']}"
            d = LOGS / s["app"] / rel["version"]; d.mkdir(parents=True, exist_ok=True)
            wheels = (ROOT / plan["wheelhouse"]).resolve() / f"{s['app']}-{rel['version']}"
            build = ["docker", "build", "--network", "none", "--build-context", f"wheels={wheels}",
                     "--build-arg", f"APP_VERSION={rel['version']}",
                     "--build-arg", f"BASE_IMAGE={plan['base_image']}", "-t", tag]
            build.append(str(ROOT / s["recipe"]))
            rc, out, dur = sh(build, timeout=plan["build_timeout_s"])
            (d / "build.log").write_text(out)
            rec = {"app": s["app"], "framework": s["framework"], "bac_bench_id": s["bac_bench_id"],
                   "repo": s["repo"], "tag": rel["tag"], "version": rel["version"], "role": rel["role"],
                   "artifact": f"PyPI {s['app']}=={rel['version']}",
                   "build_command": " ".join(build), "wheelhouse": str(wheels),
                   "build_exit": rc, "build_seconds": round(dur, 1), "build_ok": rc == 0,
                   "image_id": None, "startup_ok": False, "health_seconds": None, "egress_blocked": None,
                   "failure_reason": None, "logs": str(d.relative_to(ROOT)),
                   "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            if rc != 0:
                rec["failure_reason"] = "build failed (see build.log tail)"
                results.append(rec); continue
            rec["image_id"] = sh(["docker", "image", "inspect", tag, "--format", "{{.Id}}"])[1].strip()
            freeze = sh(["docker", "run", "--rm", "--network", "none", tag, "cat", "/opt/app/FREEZE.txt"])[1]
            (d / "pip_freeze.txt").write_text(freeze)
            name = f"al-g2-{s['app']}-{rel['version'].replace('.', '-')}"
            sh(["docker", "rm", "-f", name])
            envs = sum((["-e", f"{k}={v}"] for k, v in (s.get("run_env") or {}).items()), [])
            rc, out, _ = sh(["docker", "run", "-d", "--name", name, "--network", plan["network"], *envs, tag])
            if rc != 0:
                rec["failure_reason"] = f"container start failed: {out.strip()[-300:]}"
                results.append(rec); continue
            ip = sh(["docker", "inspect", name, "--format",
                     "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}"])[1].strip()
            url = f"http://{ip}:{s['port']}{s['health_path']}"
            t0 = time.monotonic(); ok = False
            while time.monotonic() - t0 < plan["health_timeout_s"]:
                if http_ok(url):
                    ok = True; break
                time.sleep(2)
            rec["startup_ok"] = ok
            rec["health_seconds"] = round(time.monotonic() - t0, 1) if ok else None
            rec["health_url_inside_sandbox"] = f"<container-ip>:{s['port']}{s['health_path']}"
            # egress test from inside the sandbox container
            probe = ("import urllib.request,sys\n"
                     "try:\n urllib.request.urlopen('https://pypi.org',timeout=5); print('EGRESS_OPEN')\n"
                     "except Exception as e:\n print('EGRESS_BLOCKED', type(e).__name__)")
            eg = sh(["docker", "exec", "-e", "HTTPS_PROXY=", "-e", "https_proxy=", name, "/opt/app/bin/python", "-c", probe], timeout=30)[1]
            rec["egress_blocked"] = "EGRESS_BLOCKED" in eg
            if not ok:
                rec["failure_reason"] = "health check did not succeed within timeout"
            (d / "run.log").write_text(sh(["docker", "logs", name])[1])
            sh(["docker", "rm", "-f", name])
            rec["container_removed"] = sh(["docker", "inspect", name])[0] != 0
            results.append(rec)
            print(f"{s['app']} {rel['version']} ({rel['role']}): build={rec['build_ok']} "
                  f"start={rec['startup_ok']} egress_blocked={rec['egress_blocked']}", flush=True)
    (LOGS / "results.json").write_text(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "experiments/configurations/g2_docker_feasibility.yaml")))
