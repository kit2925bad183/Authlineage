# AUTHLINEAGE-Bench — specification

Version 0.1.0 (2026-11-21). This release contains the **controlled (semi-synthetic) portion only**. The
**natural historical portion is PENDING** and will not be released until (a) the two seed-dataset
permission requests are answered, (b) the upstream licences are confirmed, and (c) two human annotators
complete the route-correspondence and intent annotation with Cohen's κ ≥ 0.6.

## 1. Purpose

Evaluate whether a method can detect authorization regressions across web-application releases while
distinguishing genuine regressions from intended policy changes, uncertain cases and insufficient
evidence. The controlled portion establishes, with known ground truth, that the implemented algorithms
behave as designed and that each component is necessary. It is explicitly **not** evidence of real-world
prevalence or accuracy.

## 2. Data categories (Phase 6.2) and labels (Phase 6.3)

Every case is a (fix, later-release) instance built from declarative specs over one controlled
multi-tenant "documents" application (`authlineage/benchmark/appgen.py`). The fix always establishes
owner-only read; each later release injects a known change.

| Category | Origin | Injected change | `is_regression` | `triage_label` | regressed route |
|---|---|---|---|---|---|
| REG_direct | B (semi-synthetic) | read guard removed again | true | REGRESSION | original |
| REG_moved | B | operation duplicated to `/api/v2/...` without the guard | true | REGRESSION | moved route |
| REG_bulk | B | unguarded bulk endpoint added | true | REGRESSION | bulk route |
| REG_archived | B | guard weakened for archived state | true | REGRESSION | original |
| INTENDED | C (intentional) | same-tenant read, with changelog + test | false | INTENDED | — |
| UNCERTAIN | D (ambiguous) | same-tenant read, only a vague commit message | false | UNCERTAIN | — |
| NOCHANGE | — | fix retained | false | NO_RELAXATION | — |

Route-correspondence labels (SAME_OPERATION / DIFFERENT_OPERATION / CANNOT_DETERMINE) are known by
construction for the controlled portion: the moved/bulk/renamed routes are SAME_OPERATION; the
`duplicate` route used as a hard negative is DIFFERENT_OPERATION (same read effect, but it creates a
copy). These definitions and examples are in `docs/ANNOTATION_GUIDELINES.md`; for the natural portion
they require human annotation.

## 3. Composition (this release)

30 instances × 7 categories = **210 cases**: 120 regression, 90 non-regression. Instances are
independent clusters (seed 0–29). Categories A (natural) is **empty in this release** (PENDING).

## 4. Splits (Phase 6.5)

Split by instance seed, never by individual case: dev = seeds 0–8 (30%), test = seeds 9–29 (70%).
Calibration and any threshold selection use dev only. For the controlled portion the SRE threshold uses
the design default (τ = 0.5) and was not tuned on the test seeds.

## 5. What is known by construction vs. what needs annotation

- Controlled portion: every label is determined by the generating spec → no human annotation, no
  leakage risk beyond the shared app substrate (mitigated by seed-level clustering).
- Natural portion (PENDING): real vulnerable/fixed/later releases from the seed lists; route
  correspondence and intent must be human-annotated (two annotators, κ ≥ 0.6) before any natural result
  is reported.

## 6. Reconstruction

`python scripts/run_experiment.py 30` regenerates every case and result deterministically (seed
20261121). The manifest `benchmarks/controlled/BENCHMARK_MANIFEST.json` lists every case with its label.
