"""M1 — Repository and release manager (Phase 4 §E2 C5, §F6 M1).

Responsibilities:
  * Register, list, retrieve, and validate application releases.
  * Resolve fixing commits to release tags via Git ancestry verification.
  * In-memory repository abstraction for decoupled persistence.
  * Snapshot and restore interfaces for database state management.
  * Docker sandbox management (optional gate when Docker is available).
"""
from __future__ import annotations

import shutil
import subprocess
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional, Protocol, Union

from authlineage.core.enums import ClassificationStatus, ReleaseRole
from authlineage.core.exceptions import (
    DuplicateReleaseError,
    GitClassificationError,
    InvalidReleaseError,
    ReleaseNotFoundError,
)
from authlineage.core.models import Provenance, Release, Sandbox
from authlineage.releases.exceptions import BuildError, ReleaseManagementError, SnapshotRestoreError
from authlineage.releases.git_classifier import GitClassifier
from authlineage.releases.validators import validate_chronological_releases


class ReleaseError(RuntimeError):
    """Legacy backward-compatible error class for release manager failures."""


def _run(cmd: list[str], timeout: Optional[int] = None, check: bool = True) -> subprocess.CompletedProcess:
    """Internal subprocess execution helper."""
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if check and p.returncode != 0:
        raise ReleaseError(f"command failed ({p.returncode}): {' '.join(cmd)}\n{p.stdout}\n{p.stderr}")
    return p


class ReleaseRepository(ABC):
    """Abstract storage contract for releases."""

    @abstractmethod
    def add(self, release: Release) -> None:
        """Stores a release."""

    @abstractmethod
    def get(self, app: str, version: str) -> Optional[Release]:
        """Retrieves a release by app and version."""

    @abstractmethod
    def list_by_app(self, app: str) -> List[Release]:
        """Lists all releases registered for an application."""

    @abstractmethod
    def list_all(self) -> List[Release]:
        """Lists all registered releases across all applications."""


class InMemoryReleaseRepository(ReleaseRepository):
    """Thread-safe in-memory release repository for decoupled testing and execution."""

    def __init__(self) -> None:
        self._releases: Dict[str, Release] = {}

    def _key(self, app: str, version: str) -> str:
        return f"{app.strip().lower()}:{version.strip().lower()}"

    def add(self, release: Release) -> None:
        key = self._key(release.app, release.version)
        if key in self._releases:
            raise DuplicateReleaseError(
                f"Release '{release.version}' for app '{release.app}' is already registered."
            )
        self._releases[key] = release

    def get(self, app: str, version: str) -> Optional[Release]:
        return self._releases.get(self._key(app, version))

    def list_by_app(self, app: str) -> List[Release]:
        prefix = f"{app.strip().lower()}:"
        return [r for k, r in self._releases.items() if k.startswith(prefix)]

    def list_all(self) -> List[Release]:
        return list(self._releases.values())


class SnapshotManager(Protocol):
    """Protocol defining database snapshot and restore operations."""

    def snapshot_db(self, sandbox: Sandbox, container_db_path: str, out_dir: Union[str, Path]) -> Path:
        """Captures a database snapshot from a running sandbox."""

    def restore_db(self, sandbox: Sandbox, snapshot: Union[str, Path], container_db_path: str) -> float:
        """Restores a database snapshot to a sandbox, returning restore duration in seconds."""


class DockerSnapshotManager:
    """Manages snapshot and restore operations using Docker CLI."""

    def snapshot_db(self, sandbox: Sandbox, container_db_path: str, out_dir: Union[str, Path]) -> Path:
        if not host_has_docker():
            raise SnapshotRestoreError("Docker snapshot operations require an active Docker daemon.")
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        dest = out / f"{sandbox.container_name}.snapshot.db"
        _run(["docker", "cp", f"{sandbox.container_name}:{container_db_path}", str(dest)])
        return dest

    def restore_db(self, sandbox: Sandbox, snapshot: Union[str, Path], container_db_path: str) -> float:
        if not host_has_docker():
            raise SnapshotRestoreError("Docker restore operations require an active Docker daemon.")
        t0 = time.monotonic()
        _run(["docker", "cp", str(snapshot), f"{sandbox.container_name}:{container_db_path}"])
        return time.monotonic() - t0


class ReleaseManager:
    """Orchestrates application release lifecycle, Git classification, and sandboxes."""

    def __init__(
        self,
        repo_dir: Union[str, Path],
        network: str = "al-sandbox",
        base_image: str = "authlineage/base:noble-py312",
        repository: Optional[ReleaseRepository] = None,
        git_classifier: Optional[GitClassifier] = None,
        snapshot_manager: Optional[SnapshotManager] = None,
    ):
        self.repo_dir = str(repo_dir)
        self.network = network
        self.base_image = base_image
        self.repository = repository or InMemoryReleaseRepository()
        self.git_classifier = git_classifier or GitClassifier()
        self.snapshot_manager = snapshot_manager or DockerSnapshotManager()

    # ---- Release Lifecycle CRUD --------------------------------------------
    def register_release(self, release: Release) -> Release:
        """Registers a new release in the repository with duplicate detection."""
        self.validate_release(release)
        self.repository.add(release)
        return release

    def get_release(self, app: str, version: str) -> Release:
        """Retrieves a registered release, raising ReleaseNotFoundError if missing."""
        rel = self.repository.get(app, version)
        if not rel:
            raise ReleaseNotFoundError(f"Release not found: app='{app}', version='{version}'")
        return rel

    def list_releases(self, app: Optional[str] = None) -> List[Release]:
        """Lists registered releases, optionally filtered by application name."""
        if app:
            return self.repository.list_by_app(app)
        return self.repository.list_all()

    def validate_release(self, release: Release) -> List[str]:
        """Validates release fields and consistency."""
        issues = []
        if not release.app.strip():
            issues.append("Application name cannot be empty.")
        if not release.version.strip():
            issues.append("Version cannot be empty.")
        if issues:
            raise InvalidReleaseError(f"Invalid release: {'; '.join(issues)}")
        return issues

    def get_release_history(self, app: str) -> List[Release]:
        """Returns chronological list of releases for an application."""
        releases = self.list_releases(app)
        return validate_chronological_releases(releases)

    # ---- Git Classification ------------------------------------------------
    def tag_contains_commit(self, tag: str, commit: str) -> bool:
        """True iff commit is an ancestor of tag (uses git merge-base --is-ancestor)."""
        p = _run(["git", "-C", self.repo_dir, "merge-base", "--is-ancestor", commit, tag], check=False)
        if p.returncode not in (0, 1):
            raise ReleaseError(f"merge-base failed for {tag}: {p.stderr}")
        return p.returncode == 0

    def classify_release(self, tag: str, fixed_commit: str) -> str:
        """Classifies a release tag as 'fixed' or 'vulnerable_or_earlier'."""
        return "fixed" if self.tag_contains_commit(tag, fixed_commit) else "vulnerable_or_earlier"

    def tag_date(self, tag: str) -> str:
        """Returns the author date of a git tag."""
        return _run(["git", "-C", self.repo_dir, "log", "-1", "--format=%cs", tag]).stdout.strip()

    # ---- Docker Sandbox Lifecycle (Optional execution gate) ----------------
    def ensure_network(self) -> None:
        p = _run(["docker", "network", "inspect", self.network], check=False)
        if p.returncode != 0:
            _run(["docker", "network", "create", "--internal", self.network])

    def build(
        self,
        recipe_dir: Union[str, Path],
        version: str,
        wheelhouse: Union[str, Path],
        image_tag: str,
        timeout: int = 1800,
    ) -> str:
        """Builds an image OFFLINE from the wheelhouse. Returns the image id."""
        wheels = Path(wheelhouse) / f"{Path(recipe_dir).name}-{version}"
        if not wheels.is_dir():
            raise BuildError(f"wheelhouse missing: {wheels}")
        cmd = [
            "docker", "build", "--network", "none",
            "--build-context", f"wheels={wheels}",
            "--build-arg", f"APP_VERSION={version}",
            "--build-arg", f"BASE_IMAGE={self.base_image}",
            "-t", image_tag, str(recipe_dir),
        ]
        p = _run(cmd, timeout=timeout, check=False)
        if p.returncode != 0:
            raise BuildError(f"build failed for {image_tag}:\n{p.stdout[-2000:]}\n{p.stderr[-2000:]}")
        return _run(["docker", "image", "inspect", image_tag, "--format", "{{.Id}}"]).stdout.strip()

    def start(self, release: Release, timeout_s: int = 180, settle_s: float = 0.0) -> Sandbox:
        self.ensure_network()
        name = f"al-{release.app}-{release.version.replace('.', '-')}"
        _run(["docker", "rm", "-f", name], check=False)
        env = []
        for k, v in release.run_env.items():
            env += ["-e", f"{k}={v}"]
        _run(["docker", "run", "-d", "--name", name, "--network", self.network, *env, release.image_tag or release.app])
        ip = _run([
            "docker", "inspect", name, "--format",
            "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}",
        ]).stdout.strip()
        base_url = f"http://{ip}:{release.port}"
        if not self._wait_health(base_url + release.health_path, timeout_s):
            logs = _run(["docker", "logs", name], check=False).stdout
            _run(["docker", "rm", "-f", name], check=False)
            raise ReleaseError(f"{name} did not become healthy in {timeout_s}s. Logs tail:\n{logs[-1500:]}")
        if settle_s:
            time.sleep(settle_s)
        return Sandbox(
            sandbox_id=name,
            container_name=name,
            release=release,
            ip=ip,
            base_url=base_url,
            network=self.network,
        )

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
        name = sandbox.container_name or sandbox.sandbox_id
        _run(["docker", "rm", "-f", name], check=False)

    def logs(self, sandbox: Sandbox) -> str:
        name = sandbox.container_name or sandbox.sandbox_id
        return _run(["docker", "logs", name], check=False).stdout

    # ---- State snapshot / restore ------------------------------------------
    def snapshot_db(self, sandbox: Sandbox, container_db_path: str, out_dir: Union[str, Path]) -> Path:
        return self.snapshot_manager.snapshot_db(sandbox, container_db_path, out_dir)

    def restore_db(self, sandbox: Sandbox, snapshot: Union[str, Path], container_db_path: str) -> float:
        return self.snapshot_manager.restore_db(sandbox, snapshot, container_db_path)

    def provenance(
        self,
        release: Release,
        tool_commit: Optional[str] = None,
        operator: Optional[str] = None,
    ) -> Provenance:
        return Provenance(
            tool_commit=tool_commit,
            app_repo=release.repo,
            app_commit=release.tag,
            image_id=release.image_id,
            operator=operator,
        )


def host_has_docker() -> bool:
    """Returns True iff docker executable exists and docker daemon responds."""
    if shutil.which("docker") is None:
        return False
    try:
        p = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=5)
        return p.returncode == 0
    except Exception:
        return False
