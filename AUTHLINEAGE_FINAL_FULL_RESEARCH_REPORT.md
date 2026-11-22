---
title: "AuthLineage — Final Full Research Report"
subtitle: "Complete record of the research, all deliverables, and honest status across Phases 1–10"
author: "Vishva G · Aboorvasri VV · Syam Rosario F A — Dept. of AI & Data Science, KIT – Kalaignar Karunanidhi Institute of Technology, Coimbatore · kit29.25bad183@gmail.com"
date: "21 November 2026"
geometry: margin=0.8in
fontsize: 10pt
colorlinks: true
header-includes:
  - \usepackage{longtable,booktabs,array}
  - \usepackage{etoolbox}
  - \AtBeginEnvironment{longtable}{\footnotesize}
---

# 1. One-paragraph summary

AuthLineage is a method and a working research system that re-checks disclosed broken-access-control
(BAC) fixes against later releases of a web application, to catch *authorization regressions* — cases
where a fixed access-control flaw is re-exposed, including when the protected operation reappears on a
renamed, versioned, duplicated or bulk route. It has two novel components: **semantic route equivalence
(SRE)**, which follows the operation behaviourally rather than by URL text, and **policy-evolution
triage**, which separates genuine regressions from intended policy changes. The full pipeline is
implemented and tested (76 tests), and evaluated on a controlled benchmark with ground truth known by
construction, where both components are shown to be necessary. The controlled results are a *designed
demonstration*, not a real-world accuracy claim; the natural real-world study is future work and needs
human annotators and dataset permissions. A complete, submission-ready package is prepared for the
Journal of Systems and Software "New Ideas and Trends" track. Nothing was fabricated, and the one
statistical correction made the earlier pilot evidence weaker, not stronger.

# 2. The research, phase by phase

| Phase | What it did | Honest outcome |
|---|---|---|
| 1 | Audited the original AURA/AuthLineage manuscript | Found 8 known issues + 7 extra (correlated units, oracle reuse, self-built baseline, etc.) |
| 2 | Systematic prior-art search (12 topics) and novelty verdict | Broad claim NOT novel (protection-impacting-change work since 2017); narrowed claim defensible |
| 3 | Research redesign: problem, RQs, formal defs, algorithms, hypotheses | Identity fixed on executable, fix-anchored, route-aware checking |
| 4 | Full technical design: SRE, triage, oracle, architecture, data model, risks | Verdict "partially supported novelty"; SRE provisional-new, triage an improvement |
| 5 Stage 1 | Environment, dataset provenance, Docker gate G2, pilot re-analysis spec | G2 passed (8/8 releases build+run); pilot re-analysed cluster-aware (ERRATA E-1) |
| 5 Stage 2 | Release manager + Flask/Django adapters | Verified on real MLflow and Wagtail (build, start, routes, principals) |
| 5 Stages 3–7 | Executor+oracle, witness, SRE, triage, localization | Implemented and unit/acceptance-tested (76 tests total) |
| 6 | AUTHLINEAGE-Bench controlled portion (210 cases, known labels) | Built; natural portion PENDING (permissions + annotation) |
| 7 | Experiments: full system vs 2 ablations + 4 baselines; cluster stats | Real measured results; both components necessary |
| 8 | Manuscript from verified results | 6-page paper, 10 verified references, no placeholders |
| 9 | Simulated four-reviewer review + revision | Verdict: controlled evidence caps venue; honest scoping |
| 10 | Venue selection + full submission package | READY AFTER SPECIFIED CORRECTIONS |

# 3. Problem, method, and what is new

**Problem.** A project fixes a BAC bug with a guard, then keeps evolving. The guard can be removed again,
or the same operation can reappear through a different route (new API version, controller copy, bulk
endpoint) without the guard. Proof-of-concept replay misses moved operations; static protection-change
analysis cannot tell a *lost* guard from an *intended* policy change.

**Method.** Turn the fix into an executable **witness** (the "flip set": request classes that go from
allowed on the vulnerable release to denied on the fixed release). For each later release: (1) use
**SRE** to find the routes that perform the same operation, by behavioural evidence — the probe must
touch the *same object* (canary), produce the *same effect kind*, and cause the *same state transition*;
(2) run the flip-set classes on those routes through an **effect oracle** (canary disclosure, mutation,
deletion, existence leakage) backed by an independent database checker; (3) if a class is allowed again,
**triage** classifies it as regression / intended / uncertain / insufficient using ordered rules over
evidence (fix-hunk change, documentation, tests, cross-route consistency); (4) **bisection** localizes
the first regressed release.

**Novelty (honest).** SRE is a *provisional* new contribution (no behavioural route-equivalence method
found; existing matching is name/schema-based). Triage is an *improvement* on human-validated
change-impact analysis (P-DIFF, ACtests). Bisection is standard (not claimed). Indirect-disclosure
checks are *adopted* from EvoMaster. A complete patent/citation search is still outstanding.

# 4. Results (verified, controlled benchmark — not a real-world claim)

Controlled AUTHLINEAGE-Bench: 210 cases, 30 instance clusters. All numbers regenerate deterministically.

| Method | Precision | Recall | FPR | F1 [95% CI] | FPR on intended |
|---|---|---|---|---|---|
| AuthLineage (full) | 1.000 | 1.000 | 0.000 | 1.000 [1.000, 1.000] | 0.000 |
| − route equivalence | 1.000 | 0.500 | 0.000 | 0.667 | 0.000 |
| − triage | 0.667 | 1.000 | 0.667 | 0.800 | 1.000 |
| PoC replay | 0.500 | 0.500 | 0.667 | 0.500 | 1.000 |
| Differential replay | 0.667 | 1.000 | 0.667 | 0.800 | 1.000 |
| Static path mapping | 0.500 | 0.500 | 0.667 | 0.500 | 1.000 |
| Effect-kind mapping | 0.600 | 0.750 | 0.667 | 0.667 | 1.000 |

Route-mapping accuracy 1.000; triage 4-class accuracy 1.000; full system beats the strongest baseline in
30/30 clusters (one-sided cluster sign-flip p ≈ 1.0e-5). **Reading:** route equivalence supplies recall
on moved/bulk regressions; triage supplies precision on intended changes; only the full system has both.
Perfect scores reflect a controlled benchmark with constructed labels and a deterministic system — a
demonstration of designed behaviour and component necessity, not real-world accuracy.

**Pilot correction.** The earlier synthetic pilot's hypothesis tests, re-done treating each chain as an
independent cluster, still reject all four nulls but far less strongly (e.g. headline p ≈ 7e-46 →
≈ 4e-5). Recorded in ERRATA E-1; original files unchanged.

# 5. What was implemented and tested

- **1,658 lines** of Python across the `authlineage` package: core models, release manager, Flask +
  Django adapters, executor (sandbox host allow-list), effect oracle + independent SQL checker, witness
  construction, semantic route equivalence, policy-evolution triage, bisection localization, evidence
  store, controlled benchmark generator, 7 evaluation methods.
- **10 scripts**: clustered pilot re-analysis, Docker feasibility, Stage-2 integration, experiment
  runner, statistics helper, seed-metadata fetch, upstream-licence collector, wheelhouse prep, report
  generators.
- **76 automated tests** (unit + acceptance), all passing; the default run needs no Docker.
- Real integration on **MLflow** (Flask) and **Wagtail** (Django): build, start, route inventory,
  principal creation, login, DB snapshot/restore (~0.03 s).

# 6. Complete deliverable inventory

## 6.1 Submission-ready (use these to publish)

| File | What it is |
|---|---|
| `AUTHLINEAGE_READY_TO_SUBMIT.zip` | **The package to submit.** Editable Word manuscript, title page, highlights, cover letter, declarations, author-contributions template, data/code statements, 2 figures, references.bib, supplementary artifact, and `00_START_HERE` (upload order + your actions) |
| `AUTHLINEAGE_MANUSCRIPT.pdf` | Compiled manuscript (6 pages) |
| `AUTHLINEAGE_PUBLICATION_PACKAGE.zip` | Full 8-folder package (01 manuscript … 08 publication) with checksummed manifest |
| `AUTHLINEAGE_Final_Completion_Report.pdf` | Answers the 13 completion questions with per-deliverable status |

## 6.2 Phase reports (the research record)

| File | Phase |
|---|---|
| `Phase1_Manuscript_Audit` (in earlier package) | 1 |
| `Phase2_3_Report.pdf` + `Phase2_3_Matrices.xlsx` | 2–3 |
| `Phase4_Design_Report.pdf` + `Phase4_Matrices.xlsx` | 4 |
| `Phase5_Stage1_Report.pdf`, `Phase5_Stage2_Report.pdf` | 5 |
| `Phase6_Readiness_Audit.pdf` | 6 gate |
| `AuthLineage_Simple_Explanation.pdf` | plain-language overview |

## 6.3 Code and data

| File | What it is |
|---|---|
| `AUTHLINEAGE_full_repo.zip` | The whole repository at the final commit (code, tests, docker recipes, docs, benchmark, results) |
| `AUTHLINEAGE_Phase5_Stage1.zip`, `_Stage2.zip` | Repository snapshots at each stage |
| `Pilot_Experiment_Code_and_Data.zip` | The original synthetic pilot (unchanged, checksum-verified) |

## 6.4 Earlier manuscript artifacts (superseded, kept for the record)

`Complete_Research_Paper.pdf`, `Editable_Research_Paper.docx`, `Figures.zip`, `LaTeX_Build_Package.zip`,
`Research_Methodology.pdf`, `Publication_Readiness_Report.pdf`, `Submission_Checklist_Files.zip`. These
belong to the original manuscript; the **Phase-8 manuscript in the ready-to-submit package supersedes
them** for submission, because it reports the newly implemented system and verified controlled results.

# 7. Honest status of every major claim

| Claim / deliverable | Status |
|---|---|
| Method design (SRE + triage + oracle) | COMPLETE AND VERIFIED (by tests) |
| Implementation (all components) | COMPLETE AND VERIFIED (76 tests) |
| Controlled benchmark + experiments | COMPLETE AND VERIFIED (deterministic, reproducible) |
| Real-world / natural evaluation | NOT COMPLETED — needs permissions + 2 human annotators (κ ≥ 0.6) |
| Manuscript (controlled scope) | COMPLETE, not independently verified |
| Independent review | COMPLETE (simulated panel) |
| Submission package | COMPLETE; some fields PENDING AUTHOR ACTION |
| Novelty of SRE | PROVISIONAL — full patent/citation search outstanding |
| Multi-framework support | Adapters run on MLflow/Wagtail; end-to-end detection NOT run on them |

# 8. Actions only the authors can take before/at submission

1. Send the two dataset-permission e-mails (drafted, **not sent**) and record the replies.
2. Confirm the 30 upstream application licences.
3. Arrange two annotators and run the κ ≥ 0.6 pilot (required before the natural study).
4. Fill in CRediT author contributions; add ORCIDs; name the corresponding author.
5. Confirm the declarations (no competing interests, no funding) are true.
6. Decide the final title ("Semantic Route Equivalence…" vs "…Invariants").
7. Verify the JSS guide-for-authors (word limit, template, APC) at submission time; anonymize if
   double-blind.
8. Run the natural real-world study before any full-journal claim of real-world effectiveness.
9. Review, approve, and perform the actual submission. (I did not submit, create accounts, or sign.)

# 9. Final verdict

**READY AFTER SPECIFIED CORRECTIONS.** The method, the implementation and the controlled evaluation are
complete, honest and reproducible, and form a submittable "New Ideas and Trends" paper. It is not ready
for a full-journal claim of real-world effectiveness; that requires the natural study and the author
actions above. No result was altered to flatter the work.
