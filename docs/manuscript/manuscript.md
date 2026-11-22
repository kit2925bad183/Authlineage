---
title: "AuthLineage: Fix-Anchored Detection of Authorization Regressions Across Web-Application Releases via Semantic Route Equivalence and Policy-Evolution Triage"
author:
  - Vishva G
  - Aboorvasri VV
  - Syam Rosario F A
date: "Department of Artificial Intelligence and Data Science, KIT – Kalaignar Karunanidhi Institute of Technology, Coimbatore, India · Corresponding author: Vishva G (kit29.25bad183@gmail.com, ORCID 0009-0005-8162-138X)"
geometry: margin=0.9in
fontsize: 10pt
colorlinks: true
header-includes:
  - \usepackage{longtable,booktabs,array}
---

## Abstract

Broken access control is a leading class of web-application vulnerability. When a project fixes such a
flaw and then keeps evolving, the protected operation can be re-exposed: the guard may be removed again,
or the same operation may reappear on a renamed, versioned, duplicated or bulk route that lacks the
check. Proof-of-concept replay misses operations that have moved; static protection-change analysis
reports that protection *changed* but not whether protection was *lost* or whether the change was
*intended*. We present **AuthLineage**, a method that turns a disclosed fix into an executable
authorization witness and re-checks it against later releases, using two components: **semantic route
equivalence (SRE)**, which maps the protected operation to later-release routes by behavioural evidence
(object-identity binding, operation effect and state-transition class) rather than by URL similarity;
and **policy-evolution triage**, an interpretable rule system that classifies an observed relaxation as
regression, intended, uncertain or insufficient. We implement the full pipeline — release manager,
framework adapters, effect oracle with an independent mutation checker, witness construction, SRE,
triage and bisection localization — and demonstrate it on a controlled, ground-truth benchmark. On that
benchmark the two components are each necessary: removing SRE halves recall (moved and bulk regressions
are missed), and removing triage raises the false-positive rate on intended changes from 0 to 1.
AuthLineage detects the moved/bulk regressions that proof-of-concept replay, static-path mapping and
effect-kind-only mapping miss, while remaining silent on intended changes that those baselines flag.
These results are on a controlled benchmark with labels known by construction and are **not** a claim
about real-world prevalence or accuracy; a natural, human-annotated, multi-framework study is future
work. We release all code, the benchmark generator and the analysis scripts.

**Keywords:** broken access control; authorization regression; software evolution; regression testing;
security testing; differential testing; web application security.

## 1. Introduction

Access-control defects — broken object-level authorization (BOLA) and broken function-level
authorization (BFLA) — persist near the top of the OWASP application-security risks. A project typically
fixes a reported access-control bug with a small guard, but the surrounding code keeps changing across
releases. Two things can then reintroduce exposure. First, the guard itself can be weakened or removed
again in a later refactor. Second, and harder to catch, the *same operation* can reappear through a
different entry point — a new API version, a controller copy, or a bulk endpoint — that does not carry
the guard. The original proof-of-concept (PoC) test, pinned to the old URL, will pass while the
operation is exposed elsewhere.

Existing approaches address parts of this. PoC regression tests catch only same-route reintroductions.
Static protection-impacting-change analysis detects that an RBAC protection changed between versions,
but works on code, is version-local in its judgement, and does not separate an *unintended* loss of
protection from an *intended* policy change. Single-version authorization fuzzers and differential REST
testers check one version, or compare versions for breaking changes, but neither anchors to a disclosed
fix nor reasons about authorization intent across releases.

This paper asks whether a disclosed fix can be turned into executable evidence and re-checked against
later releases, following the operation wherever it moved, and separating genuine regressions from
intended changes. We answer with AuthLineage and evaluate the implemented system on a controlled
benchmark with known ground truth.

**Contributions.**

1. **Semantic route equivalence (SRE)** — a behavioural method for mapping a fixed operation to
   later-release routes using hard constraints on object-identity binding, operation effect and
   state-transition class, with explicit abstention (Section 5). To our knowledge this behavioural,
   fix-anchored form of route matching is new; existing cross-version endpoint matching is name- or
   schema-based (Section 3). *Novelty is provisional pending a complete prior-art search (Section 9).*
2. **Policy-evolution triage** — an interpretable, abstaining rule system that classifies an observed
   relaxation as regression/intended/uncertain/insufficient (Section 6). This adapts and improves on
   human-validated change-impact analysis from the configuration and policy settings.
3. **A full, reproducible implementation and a controlled benchmark** with an ablation and baseline
   study showing both components are necessary (Sections 7–8).

We are explicit about scope: the evaluation is controlled/semi-synthetic, and the real-world study that
would support external claims is future work (Section 9).

## 2. Background and motivation

We consider request-level authorization: for a request class $c=(\text{role}, \text{relationship},
\text{state}, \text{tenant})$ on a route $q$, the application returns allow, deny or error. A *fix*
transitions some classes from allow to deny on the protected route. A later release *regresses* the fix
if some fixed class is allowed again on a route that performs the same operation, and the change was not
intended.

A running example: a notes service fixes "any user can read any note" by adding an ownership check on
`GET /api/docs/{id}`. Three later releases each re-expose the read: (a) the check is removed again; (b) a
new `GET /api/v2/documents/{id}` is added without the check while the original stays guarded; (c) a
`POST /api/docs/bulk_get` returns notes by id with no per-item check. PoC replay on the original route
catches only (a). A fourth release legitimately lets *same-tenant* users read, documented and tested —
not a regression. A useful tool must catch (a)–(c) and stay silent on the fourth.

## 3. Related work

**Protection-impacting changes (PIC).** Laverdière and Merlo define protection-impacting changes as
changed statements that alter privilege protection, and compare statically computed protection models
across releases [PIC-SANER, PIC-IST]. Follow-up work predicts PIC commits [PIC-JIT] and studies PHP
applications [PIC-IST]. PIC is static, is not anchored to a disclosed fix, and does not separate
unintended from intended protection changes — the distinction our triage targets.

**Authorization testing and differential REST testing.** RESTler security checkers [RESTler] and
EvoMaster access-policy oracles [EvoMaster] detect BOLA/BFLA on a single version; EvoMaster's existence
oracle flags 403/404 existence leakage, which we adopt. Differential regression testing for REST APIs
[DiffREST] compares service versions to find breaking changes, but is not authorization-specific and is
not fix-anchored. Burp extensions (Autorize, AuthMatrix) support manual regression via saved
role/request matrices.

**Change-impact and policy evolution.** P-DIFF infers access-control policies from logs and helps
administrators decide whether a change is intended, pinpointing the responsible change [PDIFF]; ACtests
report access-control change impact for configuration changes and leave the intent judgement to
sysadmins [ACtests]; Margrave diffs XACML policies [Margrave]. Our triage automates evidence-based
intent triage for *code-level* releases anchored to a security fix, with explicit abstention.

**Patch-anchored analysis.** Patch-based exploit generation [APEG] and recurring-vulnerability detection
use a fix as a seed, but statically or within one version. Cross-version endpoint matching in practice
is name-based (e.g. ignoring path-parameter names) or schema-based; we found no behavioural
route-equivalence method for transporting authorization tests.

## 4. System overview

AuthLineage is a pipeline of framework-independent components with per-framework adapters:

1. **Release manager** builds each release in an isolated container, starts/stops it, and
   snapshots/restores its state.
2. **Adapters** (Flask, Django) extract routes, create test principals and log them in.
3. **Fix-to-witness** construction executes candidate request classes on the vulnerable and fixed
   releases and keeps those that flip allow→deny (the *flip set*).
4. **SRE** maps the fixed operation to later-release routes behaviourally.
5. **Effect oracle** runs the flip-set classes on mapped routes and judges the outcome, with an
   independent SQL mutation checker.
6. **Triage** classifies any observed relaxation.
7. **Localization** bisects releases to the first regressed one.

Every probe runs against local sandbox containers on a no-egress network; the executor refuses
non-sandbox hosts.

## 5. Semantic route equivalence

Let the fixed operation have descriptor $\langle \kappa, \tau, \sigma \rangle$: kind $\kappa \in
\{\text{read, list, create, update, delete, action}\}$, resource type $\tau$, and state-transition
signature $\sigma$ (changed columns and transition class). For a candidate later-release route $q'$,
AuthLineage issues *legitimate-principal* probes only (never attack probes — matching must not be
influenced by whether a route leaks) and computes:

- **$e_1$ method compatibility** (hard): $q'$'s method is in the kind's method class;
- **$e_2$ resource-identity binding** (hard): a legitimate probe to $q'$ instantiated with the target
  object returns or alters *that object's* canary;
- **$e_5$ effect compatibility** (hard): $q'$'s observed effect kind equals $\kappa$;
- **$e_6$ transition class** (hard) and column-set similarity (soft);
- **$e_4$ response-schema similarity** (soft).

A candidate must satisfy all hard constraints; the soft evidence forms a score $S=\sum_i w_i e_i$ with a
calibrated threshold $\tau_{thr}$ (default 0.5). The outcome is typed: MATCHED, MATCHED_WEAK,
NOT_FOUND_VERIFIED (all candidates rejected — *not* read as "no regression"), or ABSTAIN (some candidate
could not be instantiated). Bulk endpoints are handled by probing with the single target id in the body.
The hard constraints are the key to precision: a `duplicate` route that returns the same object but
*creates a copy* has effect kind create, fails $e_5$/$e_6$, and is correctly rejected though its read
output looks identical.

## 6. Policy-evolution triage

Given a relaxation on a matched route, triage gathers typed evidence: fix-hunk removal/modification
($E_1$, strong anti-intent), relaxation localized to a subset of equivalent routes ($E_6$, strong
anti-intent), a later fix restoring the denial (strong anti-intent); documentation/changelog ($E_3/E_4$,
weak-medium intent) and an executable test asserting the new access ($E_5$, strong intent). Ordered
rules yield REGRESSION, INTENDED (requires a test *and* documentation), UNCERTAIN, or INSUFFICIENT (when
the observation itself is not established — mapping abstained, unstable, or the legitimate control
failed). A commit message alone never establishes intent; contradictory strong evidence yields
UNCERTAIN. The system abstains rather than guessing.

## 7. Experimental setup

**Implementation.** Python 3.12; framework adapters for Flask (validated on MLflow) and Django
(validated on Wagtail), which build, start, expose routes and authenticate principals in our
release-manager integration run. The confirmatory evaluation uses a controlled, in-process benchmark
application so that every label is known by construction and runs are deterministic.

**Benchmark.** AUTHLINEAGE-Bench (controlled portion): 30 instances × 7 categories = 210 cases (120
regression, 90 non-regression). Categories cover direct guard removal, moved-route, bulk-route and
attribute (archived-state) regressions; intended changes (documented + tested); undocumented ambiguous
changes; and no-change. Instances are independent clusters; splits are by instance seed.

**Methods.** The full system; two ablations (no-SRE, no-triage); and four baselines: PoC replay (B1),
differential replay over all routes (B2), static path-similarity mapping (B3), and effect-kind-only
mapping (B5). All methods share the same oracle, principals and probe budget for fairness.

**Metrics.** Detection precision/recall/FPR/F1 (regression vs not), with cluster-bootstrap 95% CIs;
route-mapping accuracy on regressions; 4-class triage accuracy; FPR on intended changes. The headline
comparison uses a one-sided cluster sign-flip permutation test.

## 8. Results

Table 1 reports detection performance. AuthLineage attains precision/recall/F1 = 1.000 on the controlled
benchmark; removing SRE cuts recall to 0.500 (moved and bulk regressions are missed), and removing
triage raises FPR to 0.667 and FPR-on-intended to 1.000. Baselines either miss moved/bulk regressions
(B1, B3: recall 0.500) or over-alarm on intended changes (B2, B5: FPR-on-intended 1.000). Route-mapping
accuracy on regression cases is 1.000 and 4-class triage accuracy is 1.000. In the headline comparison,
AuthLineage beats the strongest-recall baseline (B2) on per-cluster correctness in 30/30 clusters
(one-sided cluster sign-flip $p \approx 1.0\times10^{-5}$).

Table 1. Detection on controlled AUTHLINEAGE-Bench (210 cases, 30 clusters). CIs from 10,000 cluster
bootstrap resamples.

| Method | Precision | Recall | FPR | F1 [95% CI] | FPR on intended |
|---|---|---|---|---|---|
| AuthLineage (full) | 1.000 | 1.000 | 0.000 | 1.000 [1.000, 1.000] | 0.000 |
| − SRE (ablation) | 1.000 | 0.500 | 0.000 | 0.667 [0.667, 0.667] | 0.000 |
| − triage (ablation) | 0.667 | 1.000 | 0.667 | 0.800 [0.800, 0.800] | 1.000 |
| B1 PoC replay | 0.500 | 0.500 | 0.667 | 0.500 | 1.000 |
| B2 differential replay | 0.667 | 1.000 | 0.667 | 0.800 | 1.000 |
| B3 static path mapping | 0.500 | 0.500 | 0.667 | 0.500 | 1.000 |
| B5 effect-kind mapping | 0.600 | 0.750 | 0.667 | 0.667 | 1.000 |

**Ablation reading.** SRE supplies recall on moved/bulk regressions; triage supplies precision on
intended changes. Only the full system has both. The perfect scores reflect a controlled benchmark whose
labels are known by construction and a deterministic system — they demonstrate designed behaviour and
component necessity, not real-world accuracy.

**Pilot re-analysis.** Separately, we re-analysed the earlier synthetic pilot treating each application
chain as an independent cluster (10,000-resample cluster bootstrap; cluster sign-flip tests;
Holm–Bonferroni). All four pre-registered hypotheses remain rejected at 0.05, but the evidence is far
less extreme than originally reported (e.g. the headline recall comparison moves from $p\approx7\times
10^{-46}$ to $p\approx4\times10^{-5}$). This correction is recorded in the project errata and the
original files are unchanged.

## 9. Discussion, threats to validity, and limitations

**Construct and external validity.** The confirmatory evaluation is controlled and semi-synthetic: one
application substrate, one framework in-process, labels by construction. It shows the algorithms work as
designed and that both novel components are necessary; it does **not** estimate real-world prevalence or
accuracy. Our Flask/Django adapters are shown to build, start and introspect real applications (MLflow,
Wagtail), but we have not run the end-to-end detection against natural regressions. A natural,
human-annotated, multi-framework study is required and is future work; it needs two independent
annotators (Cohen's κ ≥ 0.6) and dataset permissions that are pending.

**Internal validity.** We fixed a bug where destructive probes were not state-restored between calls,
which had unfairly weakened a baseline; the corrected results are reported. Baselines share the oracle,
principals and budget. The benchmark was designed by us; a reviewer should read the perfect scores as a
controlled demonstration, not a competitive result.

**Novelty.** SRE is a provisional new contribution; triage is an improvement on human-validated
change-impact analysis; localization is standard bisection (not claimed as novel); indirect-disclosure
checks are adopted from EvoMaster. A complete patent and citation search is outstanding. We do not claim
fully automatic fix-to-witness extraction (human confirmation is required) nor multi-framework support
beyond the adapters actually tested.

## 10. Ethical considerations and reproducibility

All probing runs against locally built sandbox containers on a no-egress network; the executor refuses
non-sandbox hosts; destructive probes use restored snapshots. No production system is tested. For any
finding on a current real release, responsible disclosure (private report, 90-day embargo) applies;
synthetic/injected cases are never reported upstream. All code, the benchmark generator, the experiment
runner and the analysis scripts are released; results regenerate deterministically (seed 20261121).

## 11. Conclusion and future work

AuthLineage re-checks disclosed access-control fixes against later releases, following operations that
move via behavioural route equivalence and separating regressions from intended changes via evidence
triage. On a controlled benchmark both components are necessary and the system outperforms PoC replay,
differential replay and simpler route-mapping baselines. The essential next step is the natural
real-world study — the controlled results motivate it but cannot substitute for it.

## References

See `REFERENCES.bib`. Key verified sources: protection-impacting changes [PIC-SANER, PIC-IST, PIC-JIT];
RESTler security checkers [RESTler]; EvoMaster access-policy oracles [EvoMaster]; differential
regression testing for REST APIs [DiffREST]; P-DIFF [PDIFF]; ACtests [ACtests]; Margrave [Margrave];
APEG [APEG].
