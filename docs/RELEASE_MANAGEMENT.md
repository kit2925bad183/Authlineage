# AuthLineage: Release Management & Git Classification Subsystem

**Package:** `authlineage.releases`  
**Specification Version:** 1.0.0-PROD  
**Document ID:** `docs/RELEASE_MANAGEMENT.md`  
**Status:** COMPLETE (Phase 2 Baseline)  

---

## 1. Overview

The release management subsystem tracks application evolution across software versions, automates Git ancestry classification, manages sandbox lifecycles, and maintains state snapshot/restore contracts. It provides a clean, decoupled service architecture:
- `ReleaseRepository`: Abstract storage protocol enabling independent in-memory or database-backed release tracking.
- `GitClassifier`: Deterministic Git ancestry classification using `git merge-base --is-ancestor`.
- `SnapshotManager`: Interface contract for zero-contamination database state rollbacks.
- `ReleaseManager`: High-level orchestrator coordinating release registration, validation, and historical ordering.

---

## 2. Release Registration & Lifecycle

### 2.1 Registration & Duplicate Detection
Releases are registered via `ReleaseManager.register_release(release: Release)`.
- **Validation:** Every release undergoes field validation (`validate_release()`) ensuring non-empty application identifiers, semver parsing, valid ports, and authorized network hosts.
- **Duplicate Prevention:** Attempts to register a release with an existing `(app, version)` pair raise `DuplicateReleaseError`.
- **Chronological Ordering:** `get_release_history(app)` parses version identifiers into semver tuples `(major, minor, patch)` and returns releases in chronological sequence.

```python
repo = InMemoryReleaseRepository()
manager = ReleaseManager(repo_dir="/path/to/repo", repository=repo)

rel_v1 = Release(app="doc-svc", framework="flask", version="1.0.0", tag="v1.0.0", role="vulnerable")
rel_v2 = Release(app="doc-svc", framework="flask", version="1.0.1", tag="v1.0.1", role="fixed")

manager.register_release(rel_v1)
manager.register_release(rel_v2)
history = manager.get_release_history("doc-svc")
# [Release(version="1.0.0"), Release(version="1.0.1")]
```

---

## 3. Git Vulnerability & Fix Classification

### 3.1 `git merge-base --is-ancestor` Mechanics
Determining whether a release tag incorporates a security fix must not rely on fragile string matching in commit messages or changelogs. AuthLineage uses Git's internal commit graph traversal:

```bash
git -C <repo_path> merge-base --is-ancestor <fixing_commit> <release_tag>
```

**Interpretation of Exit Codes:**
- **Exit Code 0 (`ClassificationStatus.FIXED_VERIFIED`):** The fixing commit is an ancestor of the tag's commit. The tag's code tree contains the fix.
- **Exit Code 1 (`ClassificationStatus.FIX_NOT_PRESENT`):** The fixing commit is not an ancestor of the tag's commit. The fix has not been merged into this release line (classified as vulnerable or earlier).
- **Exit Code $\ge 2$ or Exception (`ClassificationStatus.CLASSIFICATION_ERROR`):** An unexpected Git failure occurred (missing reference, non-existent repository, shallow clone truncation). Raises `GitClassificationError`.

### 3.2 Secure Subprocess Execution Invariants
- `shell=False` is strictly enforced on all Git invocations.
- Repository path is explicitly passed via `-C <repo_path>`.
- Configurable execution timeouts prevent indefinite blocking on corrupted repositories.
- Git errors are never silently converted into "vulnerable" labels. If Git fails, an explicit `GitClassificationError` is reported.

---

## 4. State Snapshot & Restore Contracts

### 4.1 The Non-Contamination Invariant
Authorization probes—especially destructive operations (`POST`, `PUT`, `DELETE`)—modify application database state. To prevent state contamination from corrupting subsequent probes:
$$\text{Clean State} \xrightarrow{\text{Snapshot}} S_0 \xrightarrow{\text{Probe}} S_1 \xrightarrow{\text{Diff Verification}} \Delta \xrightarrow{\text{Restore}} S_0$$

### 4.2 Snapshot Interfaces & Unsupported-Operation Handling
- `SnapshotManager` protocol defines:
  - `snapshot_db(sandbox: Sandbox, container_db_path: str, out_dir: Path) -> Path`
  - `restore_db(sandbox: Sandbox, snapshot: Path, container_db_path: str) -> float`
- **Docker-Independent Architecture:** When running in-process (the default and fast evaluation path), state is managed directly in memory via `appgen.py:Store.snapshot()` and `Store.restore()`.
- **Docker Gate:** When Docker is absent or offline, attempting Docker container snapshot operations raises `SnapshotRestoreError("Docker snapshot operations require an active Docker daemon.")` with clear, honest error reporting.

---

## 5. Classification Limitations & Caveats

1. **Shallow Repositories (`--depth 1`):** In CI environments using shallow clones, Git lacks complete commit history. `git merge-base --is-ancestor` will fail with exit code 128 unless the repository is unshallowed (`git fetch --unshallow`).
2. **Rebased or Cherry-Picked Fixes:** If a fix was cherry-picked onto a maintenance branch rather than merged, Git commit SHAs differ. In such cases, the commit SHA of the cherry-pick on that specific branch must be supplied.
3. **Squashed Merges:** A squashed merge creates a new commit SHA. Lineage verification must reference the squashed commit on the mainline branch.

