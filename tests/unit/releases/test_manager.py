"""Unit tests for the ReleaseManager service and repository subsystem."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from authlineage.core.enums import ReleaseRole
from authlineage.core.exceptions import (
    DuplicateReleaseError,
    InvalidReleaseError,
    ReleaseNotFoundError,
)
from authlineage.core.models import Provenance, Release, Sandbox
from authlineage.releases.exceptions import SnapshotRestoreError
from authlineage.releases.manager import (
    InMemoryReleaseRepository,
    ReleaseError,
    ReleaseManager,
)


class TestReleaseManager:
    @pytest.fixture
    def manager(self, tmp_path: Path) -> ReleaseManager:
        repo = InMemoryReleaseRepository()
        return ReleaseManager(repo_dir=str(tmp_path), repository=repo)

    def test_register_and_get_release(self, manager: ReleaseManager):
        r = Release(
            app="doc-service",
            framework="flask",
            version="1.0.0",
            tag="v1.0.0",
            role=ReleaseRole.VULNERABLE,
            port=5000,
        )
        registered = manager.register_release(r)
        assert registered.version == "1.0.0"

        fetched = manager.get_release("doc-service", "1.0.0")
        assert fetched.app == "doc-service"
        assert fetched.role == ReleaseRole.VULNERABLE

    def test_duplicate_registration_rejected(self, manager: ReleaseManager):
        r = Release(
            app="doc-service",
            framework="flask",
            version="1.0.0",
            tag="v1.0.0",
            role=ReleaseRole.VULNERABLE,
        )
        manager.register_release(r)
        with pytest.raises(DuplicateReleaseError, match="already registered"):
            manager.register_release(r)

    def test_get_nonexistent_release_raises_error(self, manager: ReleaseManager):
        with pytest.raises(ReleaseNotFoundError, match="Release not found"):
            manager.get_release("unknown-app", "9.9.9")

    def test_list_releases_filtering(self, manager: ReleaseManager):
        r1 = Release(app="app-a", framework="flask", version="1.0", tag="v1.0")
        r2 = Release(app="app-a", framework="flask", version="1.1", tag="v1.1")
        r3 = Release(app="app-b", framework="django", version="2.0", tag="v2.0")

        manager.register_release(r1)
        manager.register_release(r2)
        manager.register_release(r3)

        assert len(manager.list_releases()) == 3
        app_a_releases = manager.list_releases("app-a")
        assert len(app_a_releases) == 2
        assert {r.version for r in app_a_releases} == {"1.0", "1.1"}

    def test_release_chronological_ordering(self, manager: ReleaseManager):
        # Register out of order
        r3 = Release(app="app-order", framework="flask", version="2.1.0", tag="v2.1.0")
        r1 = Release(app="app-order", framework="flask", version="1.0.0", tag="v1.0.0")
        r2 = Release(app="app-order", framework="flask", version="1.10.0", tag="v1.10.0")

        manager.register_release(r3)
        manager.register_release(r1)
        manager.register_release(r2)

        history = manager.get_release_history("app-order")
        assert [r.version for r in history] == ["1.0.0", "1.10.0", "2.1.0"]

    def test_snapshot_restore_requires_docker_when_absent(self, manager: ReleaseManager):
        sandbox = Sandbox(sandbox_id="sbx-test", container_name="al-test")
        with patch("authlineage.releases.manager.host_has_docker", return_value=False):
            with pytest.raises(SnapshotRestoreError, match="require an active Docker daemon"):
                manager.snapshot_db(sandbox, "/data/app.db", "/tmp")

            with pytest.raises(SnapshotRestoreError, match="require an active Docker daemon"):
                manager.restore_db(sandbox, "/tmp/snap.db", "/data/app.db")

    def test_provenance_generation(self, manager: ReleaseManager):
        r = Release(app="test-app", framework="flask", version="1.0", tag="v1.0", repo="https://repo.git")
        prov = manager.provenance(r, tool_commit="deadbeef", operator="tester")
        assert prov.tool_commit == "deadbeef"
        assert prov.app_repo == "https://repo.git"
        assert prov.operator == "tester"
        assert prov.created_at.endswith("+00:00")

