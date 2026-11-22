# Phase 5 — Stage 2 completion report (M1 release manager + M9 Flask/Django adapters)

Date: 2026-11-21. Environment: Ubuntu 24.04 cloud sandbox, CPython 3.13.18 (host), Docker 29.10.0,
images on CPython 3.12.3. Commit: see repository log. Windows path still NOT TESTED here.

## 1. What was built

| Module | File | Status |
|---|---|---|
| Core data models (Release, Sandbox, Route, Principal, Provenance) | `authlineage/core/models.py` | IMPLEMENTED, unit-tested |
| M1 release manager (git classify, offline build, start/stop, health, snapshot/restore, provenance) | `authlineage/releases/manager.py` | IMPLEMENTED, unit- + integration-tested |
| M9 adapter interface + pure route extractor | `authlineage/adapters/base.py` | IMPLEMENTED, unit-tested |
| M9 Flask adapter (MLflow): routes, principals, login | `authlineage/adapters/flask_mlflow.py` | IMPLEMENTED, integration-tested on MLflow |
| M9 Django adapter (Wagtail): routes, principals, login | `authlineage/adapters/django_wagtail.py` | IMPLEMENTED, integration-tested on Wagtail |
| Fixture Flask app (known route list) | `fixtures/flask_min/app.py` | for the 100%-recall test |
| Stage 2 integration harness | `scripts/stage2_integration.py` | IMPLEMENTED, RUN |

## 2. Integration results (real containers, recorded in `experiments/logs/stage2/results.json`)

| App | Version | Role | Built | Started | Routes | Target route present | Principals | Logins | DB restore (s) |
|---|---|---|---|---|---|---|---|---|---|
| mlflow | 3.10.1 | vulnerable | yes | yes | 330 | yes (`logged-models`) | 2 | 2 | 0.024 |
| mlflow | 3.11.1 | fixed | yes | yes | 357 | yes | 2 | 2 | 0.030 |
| wagtail | 6.3.5 | vulnerable | yes | yes | 246 | yes (`/admin/`) | 2 | 2 | 0.025 |
| wagtail | 6.3.6 | fixed | yes | yes | 246 | yes | 2 | 2 | 0.023 |

Observations (not yet interpreted as findings): the fixed MLflow release exposes 27 more routes than the
vulnerable one (357 vs 330) — consistent with the fix adding an authorization-validated endpoint, but
this is a route-count difference, **not** a verified behavioural regression. Wagtail's route count is
unchanged across the pair. The git tag/role classification is self-consistent for all four releases.
DB snapshot+restore is well under the 2 s target (host-side `docker cp` of a small SQLite file).

## 3. Acceptance criteria (Phase 4 §F6/F7)

| Criterion | Met? | Evidence |
|---|---|---|
| M1: ≥2 apps × ≥3 releases build and start | **Yes** | Stage 2 builds+starts 2 releases/app via the manager; the other 2 releases/app were shown buildable+startable by Gate G2 — 4 releases/app total |
| M1: restore time measured | **Yes** | `restore_seconds` recorded per release (~0.03 s) |
| M9: route inventory 100% recall on a fixture app | **Yes** | `test_flask_fixture_100pct_recall` (unit) |
| M9: adapter passes integration tests on a real app | **Yes** | `tests/acceptance/test_stage2.py` over `results.json` (MLflow + Wagtail) |
| M9: do not claim 100% recall on real apps | **Respected** | Real-app route counts are reported, not claimed complete |

## 4. Tests

40 tests pass (25 unit, 10 Stage 1 acceptance, 5 Stage 2 acceptance). Report:
`docs/test_reports/STAGE2_TESTS.md`. The default `pytest` run needs no Docker; the Stage 2 acceptance
tests read the recorded `results.json` and skip if it is absent.

## 5. Honest scope and limits

- The Django adapter records method `ANY` per route (Django URL patterns carry no HTTP method); method
  refinement is deferred to the executor/SRE stages. So its route count is pattern-level, not
  method-level. This is noted, not hidden.
- MLflow route inventory introspects the tracking WSGI app's URL map; FastAPI-only mounts may be
  under-counted. The target auth route is present, which is what Stage 3 needs.
- Principal labels `owner`/`other-user` are generic here. MLflow has no tenant model, so tenant labels
  will collapse to "other user"; Wagtail uses Django groups/permissions. Mapping labels to each app's
  real permission model is part of witness construction (Stage 4), not done yet.
- **No authorization probing yet.** Stage 2 only checks the plumbing (build, start, routes, login,
  snapshot). Whether a non-owner can reach another user's object — the actual research question — is the
  effect oracle in Stage 3 and has not been implemented or run.

## 6. Where this sits in the overall request (Phases 7–10)

Phases 7–10 (experiments, manuscript, review, submission) remain blocked. They need the full system
(Stages 3–8) plus a real annotated benchmark (Phase 6), which requires the authors' two human annotators
and the dataset permission e-mails. Stage 2 is one step of the Stage 2–8 build that makes those phases
possible; it does not by itself produce any experimental result.

## 7. Next permitted step

Stage 3: the execution engine and authorization effect oracle (`authlineage/execution/`,
`authlineage/oracle/`), with the sandbox host allow-list and the independent SQL mutation checker. This
is the stage that performs authorization probing, and it will be built as tested modules with the
safety guardrails from `SECURITY.md`.
