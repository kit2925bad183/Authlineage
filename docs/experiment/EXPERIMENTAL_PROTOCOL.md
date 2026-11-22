# Experimental protocol — controlled evaluation (Phase 7)

Frozen before reading results. Seed 20261121. All outputs regenerable with `scripts/run_experiment.py`.

**Research questions (controlled evaluation of the implemented system).** RQ1: does AuthLineage detect
injected authorization regressions? RQ2: does semantic route equivalence add detection over simpler
route mapping? RQ3: does policy-evolution triage reduce false positives on intended changes while
retaining regression recall? RQ4 (framework breadth) and RQ5 (natural incomplete-evidence behaviour) are
**out of scope for this controlled release** (RQ4 needs more adapters/apps; RQ5 needs the natural
benchmark) and are reported as PENDING.

**Units & clustering.** Unit = one (fix, later-release) case. Cluster = instance seed (0–29). Metrics are
computed over all cases; uncertainty uses cluster bootstrap and a cluster sign-flip test.

**Independent variable:** method (AL-full, two ablations, four baselines). **Dependent variables:**
regression detected (bool), triage label, mapped route. **Controlled:** app substrate, principals,
canaries, oracle, probe budget — identical across methods (fair comparison, Phase 4 §F2).

**Metrics.** Detection precision/recall/FPR/F1 (regression vs not); F1 cluster-bootstrap 95% CI;
route-mapping accuracy on regression cases; 4-class triage accuracy; FPR on INTENDED cases.

**Exclusions / missing data:** none in the controlled portion (every case is fully specified and
buildable). A witness that cannot be built yields INSUFFICIENT (counted, not dropped).

**Natural vs semi-synthetic (Phase 7.7).** This release reports semi-synthetic results ONLY. No natural
results exist; they must never be merged with these.
