# AuthLineage — Phase 5 readiness audit (prerequisite check for Phases 6–10)

Date: 2026-11-21. Repository commit audited: `18287c4` (Phase 5 Stage 1). Audit performed by running the code
and tests, not by reading reports alone.

## 1. Verdict

**Phase 6 may NOT start.** Rule 2 of the master prompt requires the release manager, adapters, route
inventory, authorization execution, effect oracle, mutation checker, SRE and triage to exist and be tested
before a benchmark is built around them. **None of these components exists yet.** Phases 7–10 depend on
Phase 6 and are blocked in turn. Nothing for Phases 6–10 was generated, to avoid producing a benchmark,
results or a manuscript without evidence behind them.

## 2. What was checked (evidence)

| Check | Command / method | Result |
|---|---|---|
| Git history | `git log` | 1 commit (Stage 1). No Stage 2+ work |
| Package contents | `find authlineage -name '*.py'` | Only `authlineage/__init__.py` (7 lines) |
| Component search | grep for release/adapter/inventory/sre/triage/oracle/executor/witness/localiz/store in the package | 0 files for every component |
| Test suite | `python -m pytest -q` | 23 passed (all Stage 1 tests) |
| Pilot originals | `sha256sum -c exp/PILOT_ORIGINALS.sha256` | All 15 files intact |
| Docker | `docker info`, `docker images` | Daemon had stopped (sandbox restart); restarted. All 9 Stage 1 images still present |
| Release wheelhouses | `ls work/wheelhouse` | Present for all 8 releases |

## 3. Readiness against the Phase 6.1 audit list

| # | Phase 6.1 item | Phase 5 module | Status | Why Phase 6 needs it |
|---|---|---|---|---|
| 1 | Phase 5 implementation | Stages 2–8 | **NOT STARTED** | — |
| 2 | Release manager + framework adapters | M1, M9 | **NOT IMPLEMENTED** | Natural cases need each release built, started, reset and logged in, repeatably |
| 3 | Route inventory + authorization execution | M3, M5 (executor) | **NOT IMPLEMENTED** | Route-pair candidates for annotation come from inventories; behaviour labels come from executed requests |
| 4 | Effect oracle + independent mutation checker | M5 (oracle, sqlcheck) | **NOT IMPLEMENTED** | A case's "actual authorization behaviour" (6.2-A) is only known after witnesses run under the oracle |
| 5 | Semantic route equivalence | M4 | **NOT IMPLEMENTED** | Needed for the planted fixture suite and to generate candidate pairs; calibration must wait for G3 |
| 6 | Policy-change triage | M6 | **NOT IMPLEMENTED** | Needed to evaluate, not to label; but its evidence collectors (E1–E7) also produce the annotation evidence packs |
| 7 | Tests | — | 23/23 PASS (Stage 1 only) | — |
| 8 | Incomplete or unreliable components | — | Everything beyond Stage 1 | — |

What *does* exist and can be reused in Phase 6: Docker feasibility for 2 apps × 4 releases (G2 passed),
dataset provenance tooling, the seed metadata cache, the clustered statistics script, the κ tool and draft
annotation guidelines.

## 4. Non-code blockers that only the authors can remove

| Blocker | Needed for | Status |
|---|---|---|
| Permission e-mails to the two BAC-Bench author teams | Using and publishing derived seed data (6.2, 6.5 licence verification, 10.5) | **NOT SENT** |
| Human confirmation of 30 upstream licences | 6.5 licence verification | **PENDING** |
| Two independent human annotators (route correspondence and intent) | 6.4 is mandatory; κ ≥ 0.6 pilot before SRE calibration | **NOT ARRANGED**. I cannot act as an annotator; simulated annotation is forbidden by Rule 3 |
| Approval of Stage 2 subjects (MLflow, Wagtail) | M1/M9 | **AWAITING CONFIRMATION** |

## 5. Implementation tasks to resolve the prerequisites (Phase 5, in order)

| Stage | Task | Acceptance criterion (from Phase 4 §F6/F7) |
|---|---|---|
| 2 | M1 release manager (clone, tags, build, start/stop, logs, DB snapshot/restore, provenance) | 2 apps × ≥3 releases build and start via the module; restore time measured |
| 2 | M9 Flask adapter (MLflow) and Django adapter (Wagtail): routes, handlers, login, principals, fixtures, reset, health | Passes integration tests on the real application, not just fixture apps |
| 3 | M5 executor (sandbox host allow-list), oracle (8 effect checks, 5 response categories), independent SQL checker | All checks unit-tested; executor refuses non-sandbox hosts (security test) |
| 4 | M3 route inventory (adapter + OpenAPI fallback); M2 witness extraction + review CLI with effort logging | 100% recall on fixture apps; ≥1 valid witness per adapter (F non-empty on the real vulnerable/fixed pair) |
| 5 | G3 annotation pilot (authors) → M4 SRE + planted fixture suite → dev-split calibration | κ ≥ 0.6; all planted positives MATCH, hard negatives REJECT, uninstantiable ABSTAIN |
| 6 | M6 triage, M8 store/report, M10 runner | Every rule tested; byte-identical report regeneration; rerun reproduces verdicts |
| 7 | M7 localization; FastAPI/Express adapters if feasible | Correct on injected histories incl. an unbuildable commit |
| 8 | Full integration, security and acceptance tests, documentation | Generated test reports only |

Only after Stage 8 passes, and the author blockers in §4 are resolved, can Phase 6 build AUTHLINEAGE-Bench.

## 6. Consistency issue to settle before Phase 8 (recorded now)

The Phase 6–10 prompt uses the title *"AUTHLINEAGE: Fix-Anchored Authorization **Invariants** for Detecting
Access-Control Regressions Across Web Application Releases"*. Phase 4 (§A2, §A7) deliberately moved away from
"invariant" as the distinguishing word, because ABSENTIA already uses "invariant falsification", and because
the pilot showed the invariant/lattice component adds nothing beyond the flip set. Keeping "invariants" in the
title would foreground the weakest-supported part of the method. Decision needed from the authors at Phase 8.

## 7. Next permitted step

Phase 5 **Stage 2** (M1 + M9). Phase 6 remains blocked until Stage 8 passes and the §4 author actions are done.
