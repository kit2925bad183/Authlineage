# AuthLineage controlled pilot — pre-registration

Written **before** any test-split run. The dev split (seeds 0–29) may be used to debug the code.
The test split (seeds 1000–1149) is run **once**, with the frozen configuration below. Any later change
to code or configuration after the test run must be reported as a deviation.

## Benchmark (AuthLineage-Synth)
- Generated Flask applications, each with one entity type and the actions read, edit and delete. Each
  instance is a release chain v⁻, v⁺, v2–v5 (4 later releases, so 4 evaluation units per instance).
- Fix types: BOLA-read, BOLA-edit, BFLA-delete, REVOKE-read.
- Evolution events (not regressions): param rename, API move to /api/v2, entity rename, correct
  aggregate route, intended manager relaxation (read fixes only), secret encoding change, deny-style change.
- Regression operators: O1 revert, O2 weaken to tenant, O3 clone route with vulnerable check, O4 drop to
  authentication only, O5 archived-object bypass, O6 revocation bypass, O7 aggregate/bulk route leak.
- Ground truth comes from the construction: y=1 from the injection release until a refix. An exhaustive oracle
  check against the intended policy is run as a sanity check, and agreement is reported.

## Methods
- **AL-CGT (full, proposed):** lattice-maximal fix-anchored invariant + signature mapping + **canary-guided transport (new)**.
- **AL-STATIC:** same, but sibling expansion by entity token in the path (the original protocol's static heuristic).
- **A2 (AL-SIG):** signature mapping only.
- **A1 (AL-EXACT):** invariant = PoC class only.
- **A1b (AL-FLIP):** invariant = flip set only.
- **A3 (AL-STATUS):** status-code oracle (2xx = allow) instead of the effect oracle.
- **B1 (PoC replay):** exact PoC request re-sent to the same URL.
- **B4 (DIFF):** full class-matrix difference v⁺ vs v_j over the same transported routes (canary-guided), without invariants.
- A4 (no flakiness filter) and A5 (ranker) are **not evaluated**: the apps are deterministic and the
  synthetic data cannot support a meaningful learned ranker.

## Frozen configuration
k = 10 witnesses per class (sampled with replacement); m = 1 replay (deterministic apps); mapping weights
w_path=0.5, w_method=0.2, w_param=0.3, τ_map=0.5; sibling cap 10; seeds as above.

## Hypotheses (one-sided, α = 0.05, Holm–Bonferroni over H1–H4)
- **H1:** AL-CGT recall > B1 recall.
- **H2:** AL-CGT recall > A1 (AL-EXACT) recall on O2/O3/O5/O7 units.
- **H3:** AL-CGT FPR < B4 FPR on y=0 units.
- **H4 (new, CGT):** AL-CGT recall > AL-STATIC recall.

Tests: exact McNemar on paired unit outcomes. CIs: instance-clustered bootstrap, 10,000 resamples, seed 7.

## Amendment A1 (made on the dev split, BEFORE the test run)
The dev run showed that canary-guided transport (CGT) attached invariants to routes of a *different*
action, for example the edit route for a delete fix, because legitimate principals also produce effects there.
CGT now keeps a candidate route only if the legitimate probe produces the **same effect kind** (leak /
mutate / delete) as the anchored route on v⁺ ("effect-typed CGT"). The static and signature heuristics are
unchanged, as specified in the original protocol. No threshold or parameter was tuned. The dev results
before and after this change are kept in dev_results_v0 and dev_results.csv.
Sat Nov 21 09:09:51 UTC 2026
