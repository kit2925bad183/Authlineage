# Phase 5 — Stage 1 completion report

Date: 2026-11-21. Environment: Ubuntu 24.04 cloud sandbox (2 CPU, 7 GB RAM), CPython 3.13.18 on the host,
Docker Engine 29.10.0, Docker images built for CPython 3.12.3. **Windows was not available here; the
Windows instructions in README.md are NOT TESTED.**

Status words: IMPLEMENTED · TESTED · PARTIALLY IMPLEMENTED · PENDING · FAILED · NOT APPLICABLE.

## 1. Project inventory (before Stage 1)

| Item | Found | Notes |
|---|---|---|
| Synthetic pilot (`exp/`: code, CSVs, results.json, figures, pre-registration, errata) | Yes | Copied verbatim into `AUTHLINEAGE/exp/`; all 15 files hash-identical (`exp/PILOT_ORIGINALS.sha256`) |
| Raw pilot data `test_results.csv` | Yes | SHA-256 `d92459fd…08f2` (matches Phase 4 spec). Not in `FROZEN_CHECKSUMS.txt` (created after freeze) — recorded in ERRATA E-1 |
| Manuscript, Phase 1–4 reports, matrices | Yes | Used as requirements; Phase 4 report is the design authority |
| Research modules (SRE, triage, oracle, adapters …) | No | Only the pilot's synthetic Flask-test-client code exists; nothing reused yet |

## 2. Prerequisites

| Prerequisite | Status | Detail |
|---|---|---|
| Python venv + pinned deps | DONE | `requirements.txt` (6 exact pins), `requirements.lock` (full freeze) |
| Git | DONE | Repository initialised in Stage 1 |
| Docker daemon | DONE | Daemon was installed but not running; started locally |
| Container registries (Docker Hub, GHCR, ECR, GCR) | **BLOCKED in this sandbox** | Workaround: base image built with debootstrap from the Ubuntu archive; app images built **offline** from host-downloaded PyPI wheels (`--network none`). On the team's machine, Docker Hub should work (untested) |
| Passing the sandbox's network proxy into container builds | Declined by the environment | Not needed after switching to offline wheelhouse builds (better for reproducibility anyway) |
| tree-sitter, httpx, pydantic, FastAPI | Not installed | Not needed in Stage 1; added in the stage that uses them |

## 3. Gate G1 — dataset licensing: **PARTIALLY COMPLETE (blocking item: permissions)**

- Both seed repositories verified, pinned to commits, files hashed; **no licence in either**.
- Unlicensed files are kept only in the git-ignored cache; nothing is redistributed.
- Upstream licences of all 30 seed applications recorded (heuristic labels, **human confirmation pending**).
- Permission requests drafted — **NOT SENT** (must be sent by an author; I cannot send e-mail).
- Details: `docs/DATASET_PROVENANCE.md`.

## 4. Gate G2 — Docker feasibility: **PASSED (acceptance target met)**

Subjects come from the BAC-Bench seed list (no substitution): **MLflow** (Flask, GHSA-46r5-x6jq-v8g6) and
**Wagtail** (Django, GHSA-4qvv-g3vr-m348). Each has vulnerable, fixed and two later releases: **8/8 built,
8/8 started and passed the health check, 8/8 had outbound network blocked, 8/8 containers removed.**
Full table: `docs/DOCKER_FEASIBILITY_RESULTS.md` (generated from `results.json`).

Release mapping rule: vulnerable = last official release on the same line **without** the fixing commit;
fixed = first official release **with** it (verified with `git merge-base --is-ancestor`). Caveat: BAC-Bench's
"vulnerable commit" lies *after* the vulnerable release in both cases, so whether the vulnerable *behaviour*
is present in 3.10.1 / 6.3.5 is **not yet verified** — that is the job of witness execution (Stage 4).

Failed attempts are kept, not deleted (`experiments/logs/docker_feasibility/attempt*_failed/`):

| Attempt | Failure | Cause (ours) | Fix |
|---|---|---|---|
| 1 | All 8 builds failed in < 1 s | `# syntax=docker/dockerfile:1` makes BuildKit fetch a frontend from Docker Hub (blocked) | Removed the directive |
| 2 | MLflow builds OK, server crashed | `--app-name basic-auth` needs the `mlflow[auth]` extra | Install `mlflow[auth]` |
| 3 | MLflow health never OK; Wagtail build failed | MLflow: auth DB path unwritable, job-runner workers crash, host allow-list localhost-only, multi-worker DB race. Wagtail: recipe still used online `pip install` (correctly blocked by `--network none`) | `WORKDIR /data`, `--workers 1`, `--allowed-hosts *` (sandbox only), job execution disabled via env; Wagtail recipe converted to offline install |
| 4 | Wagtail project creation failed | Project name `site` clashes with a Python module | Renamed to `alsite` |

Notes: MLflow 3.10.1 shows a 0.3 s build because its layers were cached from attempt 3 (identical wheels and
instructions). Restore-time measurement belongs to M1 (Stage 2) and is **PENDING**.

## 5. Gate G3 — annotation pilot: **PENDING (tooling ready)**

`docs/ANNOTATION_GUIDELINES.md` (v0.1) and `scripts/kappa.py` (tested) exist. The 20-case pilot needs **two
human annotators** and real route pairs, which come from the route inventory (Stage 4). I did not simulate
annotators. **Order conflict noted:** the brief lists G3 as a pre-implementation gate, but its inputs only exist
after Stage 4 and annotation is scheduled in Stage 5. Resolution: G3 must pass **before SRE calibration
(Stage 5)**; it does not block Stages 2–4.

## 6. Statistical re-analysis input validation and result: **DONE**

- Input hash verified; 600 rows = 150 chains × 4 releases; originals verified before and after each run.
- The script reproduces the **original** unit-level McNemar counts and p-values exactly (acceptance test),
  which proves the hypothesis subsets are identical.
- Cluster-aware results (all four H0 still rejected; much weaker evidence than originally reported):
  see `ERRATA.md` E-1 and `exp/results/clustered/`. A second run produced a byte-identical `clustered_tests.csv` (fixed seed).

## 7. Stage 1 tasks and status

| # | Task | Status |
|---|---|---|
| S1-1 | Inventory files and environment | DONE |
| S1-2 | Repository structure, venv, pinned dependencies, git | DONE (only directories that contain real content were created) |
| S1-3 | `docs/DATASET_PROVENANCE.md`, seed fetch with hashes, upstream licences | DONE (author actions pending) |
| S1-4 | Permission request drafts | DONE — **NOT SENT** |
| S1-5 | Base image + offline release recipes + G2 harness | IMPLEMENTED, RUN |
| S1-6 | Gate G2 run | PASSED |
| S1-7 | `scripts/analyse_clustered.py` + ERRATA E-1 | IMPLEMENTED, TESTED, RUN |
| S1-8 | Annotation guidelines + kappa tool | IMPLEMENTED, TESTED; pilot PENDING |
| S1-9 | Tests + generated test report | 23 executed, 23 PASS — `docs/test_reports/STAGE1_TESTS.md` |
| S1-10 | README (setup incl. Windows), SECURITY.md | DONE; Windows steps NOT TESTED |

## 8. Blocking issues and decisions needed from the authors

1. **Send the two permission e-mails** and record the answers (G1).
2. **Confirm the upstream licences** in `benchmarks/metadata/upstream_licences.csv` (G1).
3. Arrange **two annotators** for the G3 pilot (needed by Stage 5).
4. Confirm the subjects for Stage 2: MLflow (Flask) and Wagtail (Django). Both satisfy G2.

## 9. Next stage

Stage 2 (M1 release manager, M9 Flask and Django adapters) can start: G2 passed, and the open G1/G3 items do
not block it. **Stage 2 has not been started.**
