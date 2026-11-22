# Response to reviewers (pre-emptive, for the authors to adapt)

We thank the reviewers. We agree the controlled evaluation is the central limitation and have framed the
paper accordingly rather than overclaiming.

- **R2/R3 (controlled-only, perfect scores):** We now state in the abstract, results and discussion that
  the numbers demonstrate designed behaviour and component necessity on a benchmark with labels known by
  construction, and are not real-world accuracy. We added the explicit plan and gating conditions for
  the natural study (two annotators, κ ≥ 0.6, dataset permissions).
- **R1/R4 (novelty):** We label SRE a provisional new contribution, triage an improvement on
  human-validated change-impact analysis, localization standard bisection, and indirect-disclosure
  checks adopted. A complete prior-art/patent search is listed as outstanding.
- **R3 (statistics):** We disclose the degenerate CIs and added the cluster-aware pilot re-analysis
  (with the honest weakening of the original p-values) as a separate, real statistical contribution.
- **R2 (fairness):** All baselines share the oracle, principals and budget; we fixed a state-restore bug
  that had unfairly weakened one baseline and report corrected numbers.

Unresolved by design: without the natural study we cannot claim real-world effectiveness; we disclose
this rather than hide it.
