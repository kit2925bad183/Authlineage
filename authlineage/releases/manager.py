"""M1 — Repository and release manager (Phase 4 §E2 C5, §F6 M1).

Responsibilities implemented here:
  * resolve a fixing/vulnerable commit to the right release tags (vulnerable = last release on the line
    WITHOUT the fix; fixed = first WITH it), via ``git merge-base --is-ancestor``;
  * build a release image offline from a hashed wheelhouse (reuses the Gate-G2 recipe);
  * start / stop a container on the internal sandbox network, with a health check;
  * snapshot and restore the application's SQLite database (copy-on-host via ``docker cp``), and
    measure restore time;
  * capture build/run logs and a provenance record.

Everything runs against LOCAL containers on an ``--internal`` docker network (no egress). The manager
never accepts a non-local target: it only ever addresses containers it started itself.
"""
from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path
from typing import Optional

from authlineage.core.models import Provenance, Release, Sandbox


class ReleaseError(RuntimeError):
    pass


class BuildError(ReleaseError):
    pass


def _run(cmd: list[str], timeout: Optional[int] = None, check: bool = True) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if check and p.returncode != 0:
        raise ReleaseError(f"command failed ({p.returncode}): {' '.join(cmd)}\n{p.stdout}\n{p.stderr}")
    return p


class ReleaseManager:
    def __init__(self, repo_dir: str | Path, network: str = "al-sandbox",
                 base_image: str = "authlineage/base:noble-py312"):
        self.repo_dir = str(repo_dir)
        self.network = network
        self.base_image = base_image

    # ---- git ---------------------------------------------------------------
    def tag_contains_commit(self, tag: str, commit: str) -> bool:
        """True iff ``commit`` is an ancestor of ``tag`` (the tag's code contains the commit)."""
        p = _run(["git", "-C", self.repo_dir, "merge-base", "--is-ancestor", commit, tag], check=False)
        if p.returncode not in (0, 1):
            raise ReleaseError(f"merge-base failed for {tag}: {p.stderr}")
        return p.returncode == 0

    def classify_release(self, tag: str, fixed_commit: str) -> str:
        return "fixed" if self.tag_contains_commit(tag, fixed_commit) else "vulnerable_or_earlier"

    def tag_date(self, tag: str) -> str:
        return _run(["git", "-C", self.repo_dir, "log", "-1", "--format=%cs", tag]).stdout.strip()

    # ---- docker build ------------------------------------------------------
    def ensure_network(self) -> None:
        p = _run(["docker", "network", "inspect", self.network], check=False)
        if p.returncode != 0:
            _run(["docker", "network", "create", "--internal", self.network])

    def build(self, recipe_dir: str | Path, version: str, wheelhouse: str | Path,
              image_tag: str, timeout: int = 1800) -> str:
        """Build an image OFFLINE from the wheelhouse. Returns the image id."""
        wheels = Path(wheelhouse) / f"{Path(recipe_dir).name}-{version}"
        if not wheels.is_dir():
            raise BuildError(f"wheelhouse missing: {wheels}")
        cmd = ["docker", "build", "--network", "none", "--build-context", f"wheels={wheels}",
               "--build-arg", f"APP_VERSION={version}", "--build-arg", f"BASE_IMAGE={self.base_image}",
               "-t", image_tag, str(recipe_dir)]
        p = _run(cmd, timeout=timeout, check=False)
        if p.returncode != 0:
            raise BuildError(f"build failed for {image_tag}:\n{p.stdout[-2000:]}\n{p.stderr[-2000:]}")
        return _run(["docker", "image", "inspect", image_tag, "--format", "{{.Id}}"]).stdout.strip()

    # ---- lifecycle ---------------------------------------------------------
    def start(self, release: Release, timeout_s: int = 180, settle_s: float = 0.0) -> Sandbox:
        self.ensure_network()
        name = f"al-{release.app}-{release.version.replace('.', '-')}"
        _run(["docker", "rm", "-f", name], check=False)
        env = []
        for k, v in release.run_env.items():
            env += ["-e", f"{k}={v}"]
        _run(["docker", "run", "-d", "--name", name, "--network", self.network, *env, release.image_tag])
        ip = _run(["docker", "inspect", name, "--format",
                   "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}"]).stdout.strip()
        base_url = f"http://{ip}:{release.port}"
        if not self._wait_health(base_url + release.health_path, timeout_s):
            logs = _run(["docker", "logs", name], check=False).stdout
            _run(["docker", "rm", "-f", name], check=False)
            raise ReleaseError(f"{name} did not become healthy in {timeout_s}s. Logs tail:\n{logs[-1500:]}")
        if settle_s:
            time.sleep(settle_s)
        return Sandbox(container_name=name, release=release, ip=ip, base_url=base_url, network=self.network)

    @staticmethod
    def _wait_health(url: str, timeout_s: int) -> bool:
        import httpx
        t0 = time.monotonic()
        with httpx.Client(timeout=3, trust_env=False) as c:
            while time.monotonic() - t0 < timeout_s:
                try:
                    if c.get(url).status_code < 500:
                        return True
                except Exception:
                    pass
                time.sleep(2)
        return False

    def stop(self, sandbox: Sandbox) -> None:
        _run(["docker", "rm", "-f", sandbox.container_name], check=False)

    def logs(self, sandbox: Sandbox) -> str:
        return _run(["docker", "logs", sandbox.container_name], check=False).stdout

    # ---- state snapshot/restore (SQLite file inside the container) ----------
    def snapshot_db(self, sandbox: Sandbox, container_db_path: str, out_dir: str | Path) -> Path:
        out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
        dest = out / f"{sandbox.container_name}.snapshot.db"
        _run(["docker", "cp", f"{sandbox.container_name}:{container_db_path}", str(dest)])
        return dest

    def restore_db(self, sandbox: Sandbox, snapshot: str | Path, container_db_path: str) -> float:
        """Copy a snapshot back into the container. Returns restore wall-clock seconds."""
        t0 = time.monotonic()
        _run(["docker", "cp", str(snapshot), f"{sandbox.container_name}:{container_db_path}"])
        return time.monotonic() - t0

    def provenance(self, release: Release, tool_commit: Optional[str] = None,
                   operator: Optional[str] = None) -> Provenance:
        return Provenance(tool_commit=tool_commit, app_repo=release.repo, app_commit=release.tag,
                          image_id=release.image_id, operator=operator)


def host_has_docker() -> bool:
    return shutil.which("docker") is not None and _run(["docker", "info"], check=False).returncode == 0
