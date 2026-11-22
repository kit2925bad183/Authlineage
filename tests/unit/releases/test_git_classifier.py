"""Unit tests for Git ancestry classification engine."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from authlineage.core.enums import ClassificationStatus
from authlineage.core.exceptions import GitClassificationError
from authlineage.releases.git_classifier import GitClassifier


class TestGitClassifierMocked:
    @patch("subprocess.run")
    def test_fixing_commit_is_ancestor(self, mock_run):
        mock_proc = MagicMock(returncode=0, stdout="", stderr="")
        mock_run.return_value = mock_proc

        classifier = GitClassifier()
        status = classifier.classify_ancestry(".", "v1.0.1", "a1b2c3d")
        assert status == ClassificationStatus.FIXED_VERIFIED
        assert classifier.tag_contains_commit(".", "v1.0.1", "a1b2c3d") is True
        assert classifier.classify_release(".", "v1.0.1", "a1b2c3d") == "fixed"

        # Verify command arguments and shell=False
        args, kwargs = mock_run.call_args
        assert kwargs.get("shell") is False
        assert "merge-base" in args[0]
        assert "--is-ancestor" in args[0]

    @patch("subprocess.run")
    def test_fixing_commit_is_not_ancestor(self, mock_run):
        mock_proc = MagicMock(returncode=1, stdout="", stderr="")
        mock_run.return_value = mock_proc

        classifier = GitClassifier()
        status = classifier.classify_ancestry(".", "v1.0.0", "a1b2c3d")
        assert status == ClassificationStatus.FIX_NOT_PRESENT
        assert classifier.tag_contains_commit(".", "v1.0.0", "a1b2c3d") is False
        assert classifier.classify_release(".", "v1.0.0", "a1b2c3d") == "vulnerable_or_earlier"

    def test_nonexistent_repository_raises_error(self):
        classifier = GitClassifier()
        with pytest.raises(GitClassificationError, match="Repository directory does not exist"):
            classifier.classify_ancestry("C:/nonexistent_dir_12345", "v1.0", "abc1234")

    def test_empty_arguments_raise_error(self):
        classifier = GitClassifier()
        with pytest.raises(GitClassificationError, match="Both 'tag' and 'commit' must be non-empty"):
            classifier.classify_ancestry(".", "", "abc1234")

    @patch("subprocess.run")
    def test_git_unexpected_exit_code_raises_error(self, mock_run):
        # Git fatal: Not a valid object name
        mock_proc = MagicMock(returncode=128, stdout="", stderr="fatal: Not a valid object name v9.9.9")
        mock_run.return_value = mock_proc

        classifier = GitClassifier()
        with pytest.raises(GitClassificationError, match="Git merge-base failed"):
            classifier.classify_ancestry(".", "v9.9.9", "abc1234")

    @patch("subprocess.run")
    def test_git_timeout_raises_error(self, mock_run):
        mock_run.side_effect = subprocess.TimeoutExpired(cmd=["git"], timeout=5)

        classifier = GitClassifier()
        with pytest.raises(GitClassificationError, match="Git merge-base timed out"):
            classifier.classify_ancestry(".", "v1.0", "abc1234")


class TestGitClassifierRealRepo:
    """Integration test executing real Git commands on a temporary repository."""

    def test_real_git_ancestry_verification(self, tmp_path: Path):
        repo_dir = str(tmp_path)

        # 1. Initialize repo
        subprocess.run(["git", "-C", repo_dir, "init"], check=True, capture_output=True)
        subprocess.run(["git", "-C", repo_dir, "config", "user.name", "Test Runner"], check=True)
        subprocess.run(["git", "-C", repo_dir, "config", "user.email", "test@example.com"], check=True)

        # 2. First commit (v1.0.0 - vulnerable)
        f = tmp_path / "app.py"
        f.write_text("print('v1 vulnerable')")
        subprocess.run(["git", "-C", repo_dir, "add", "."], check=True)
        subprocess.run(["git", "-C", repo_dir, "commit", "-m", "initial vulnerable commit"], check=True)
        subprocess.run(["git", "-C", repo_dir, "tag", "v1.0.0"], check=True)

        # 3. Second commit (v1.0.1 - security fix)
        f.write_text("print('v1.0.1 fixed')")
        subprocess.run(["git", "-C", repo_dir, "add", "."], check=True)
        subprocess.run(["git", "-C", repo_dir, "commit", "-m", "security fix for BAC"], check=True)
        fix_sha = subprocess.run(
            ["git", "-C", repo_dir, "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        subprocess.run(["git", "-C", repo_dir, "tag", "v1.0.1"], check=True)

        # 4. Third commit (v2.0.0 - later refactored)
        f.write_text("print('v2.0.0 refactored')")
        subprocess.run(["git", "-C", repo_dir, "add", "."], check=True)
        subprocess.run(["git", "-C", repo_dir, "commit", "-m", "refactor endpoints"], check=True)
        subprocess.run(["git", "-C", repo_dir, "tag", "v2.0.0"], check=True)

        # Execute classification
        classifier = GitClassifier()

        # v1.0.0 was created BEFORE the fix -> fix is NOT an ancestor
        assert classifier.tag_contains_commit(repo_dir, "v1.0.0", fix_sha) is False
        assert classifier.classify_release(repo_dir, "v1.0.0", fix_sha) == "vulnerable_or_earlier"

        # v1.0.1 points directly to the fix commit -> fix IS an ancestor
        assert classifier.tag_contains_commit(repo_dir, "v1.0.1", fix_sha) is True
        assert classifier.classify_release(repo_dir, "v1.0.1", fix_sha) == "fixed"

        # v2.0.0 descends from v1.0.1 -> fix IS an ancestor
        assert classifier.tag_contains_commit(repo_dir, "v2.0.0", fix_sha) is True
        assert classifier.classify_release(repo_dir, "v2.0.0", fix_sha) == "fixed"

