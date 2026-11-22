"""Git ancestry verification and vulnerability/fixed release classification engine.

Uses `git merge-base --is-ancestor` to deterministically verify whether a given
release tag's Git history contains a specific fixing commit.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Optional, Union

from authlineage.core.enums import ClassificationStatus
from authlineage.core.exceptions import GitClassificationError


class GitClassifier:
    """Performs deterministic release ancestry classification using the local Git CLI."""

    def __init__(self, default_timeout: int = 30):
        self.default_timeout = default_timeout

    def classify_ancestry(
        self,
        repo_path: Union[str, Path],
        tag: str,
        commit: str,
        timeout: Optional[int] = None,
    ) -> ClassificationStatus:
        """Determines if `commit` is an ancestor of `tag` using `git merge-base --is-ancestor`.
        
        Returns:
            ClassificationStatus.FIXED_VERIFIED: Commit is an ancestor (fix is present).
            ClassificationStatus.FIX_NOT_PRESENT: Commit is not an ancestor (vulnerable or branch without fix).
        
        Raises:
            GitClassificationError: On missing repo, missing ref, shallow clone errors, or timeout.
        """
        repo_str = str(repo_path)
        if not os.path.isdir(repo_str):
            raise GitClassificationError(f"Repository directory does not exist: '{repo_str}'")

        if not tag or not commit:
            raise GitClassificationError("Both 'tag' and 'commit' must be non-empty strings.")

        cmd = ["git", "-C", repo_str, "merge-base", "--is-ancestor", commit, tag]
        t = timeout or self.default_timeout

        try:
            p = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=t,
                shell=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise GitClassificationError(
                f"Git merge-base timed out after {t}s for tag='{tag}', commit='{commit}'."
            ) from exc
        except FileNotFoundError as exc:
            raise GitClassificationError("Git executable not found in system PATH.") from exc
        except Exception as exc:
            raise GitClassificationError(f"Unexpected error executing git: {exc}") from exc

        if p.returncode == 0:
            return ClassificationStatus.FIXED_VERIFIED
        elif p.returncode == 1:
            return ClassificationStatus.FIX_NOT_PRESENT
        else:
            stderr_msg = p.stderr.strip()
            stdout_msg = p.stdout.strip()
            detail = stderr_msg or stdout_msg or f"Exit code {p.returncode}"
            raise GitClassificationError(
                f"Git merge-base failed (exit {p.returncode}) for tag='{tag}', commit='{commit}': {detail}"
            )

    def tag_contains_commit(
        self,
        repo_path: Union[str, Path],
        tag: str,
        commit: str,
        timeout: Optional[int] = None,
    ) -> bool:
        """Returns True if `commit` is an ancestor of `tag`, False if not."""
        status = self.classify_ancestry(repo_path, tag, commit, timeout=timeout)
        return status == ClassificationStatus.FIXED_VERIFIED

    def classify_release(
        self,
        repo_path: Union[str, Path],
        tag: str,
        fixed_commit: str,
    ) -> str:
        """Maps Git ancestry to traditional release labels: 'fixed' or 'vulnerable_or_earlier'."""
        try:
            status = self.classify_ancestry(repo_path, tag, fixed_commit)
            if status == ClassificationStatus.FIXED_VERIFIED:
                return "fixed"
            return "vulnerable_or_earlier"
        except GitClassificationError:
            return "UNKNOWN"

