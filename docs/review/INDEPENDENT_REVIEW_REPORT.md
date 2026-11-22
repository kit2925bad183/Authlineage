# Independent review report (simulated four-reviewer panel)

These are simulated expert perspectives, not external peer reviews. Scores 1–5 (5 best).

## Reviewer 1 — Cybersecurity / access control
Problem is meaningful (post-fix BAC regressions are real and under-addressed). Threat model is clear
(request-level BOLA/BFLA across releases). The effect oracle with canaries, indirect disclosure,
mutation and deletion, plus an independent mutation checker, is appropriate. Concern: destructive probes
and responsible disclosure — adequately addressed (sandbox-only, host allow-list, embargo).
Scores: originality 3, technical correctness 4, significance 4, methodology 4.

## Reviewer 2 — Software engineering / testing
Release-to-release methodology is sound; the behavioural route equivalence is the interesting idea and
the duplicate-route hard negative is a convincing discriminator. Baselines share oracle/budget — fair.
**Major concern:** the confirmatory evaluation is a single, self-designed, in-process controlled app;
perfect scores are unsurprising and say nothing about real software. The adapters are shown to run on
MLflow/Wagtail but end-to-end detection on natural regressions is not demonstrated.
Scores: methodology 3, experimental strength 2, reproducibility 5, writing 4.

## Reviewer 3 — ML / evaluation methodology
Metrics are appropriate and clustered correctly by instance; the pilot re-analysis correction is
commendable and honest. **Major concern:** statistical power and external validity — deterministic
controlled cases yield degenerate CIs; there is no real-world sample. Data-leakage control (seed split)
is fine but moot given construction-by-design labels. Abstention is correctly treated as first-class.
Scores: statistical validity 3 (for what it claims), significance of evidence 2, reproducibility 5.

## Reviewer 4 — Academic editor
Clear writing and honest scoping. Novelty is real but narrow (SRE) and must survive a full prior-art
search; triage is an improvement, not a first. The paper is currently a *strong methods-and-controlled-
demonstration* paper, not an empirical-evidence paper. As-is it fits a short/tool or registered-report
track; a full journal needs the natural study.
Scores: originality 3, related-work coverage 3 (prior-art search incomplete), clarity 4, relevance 4.

## Panel summary
The work is honest, reproducible and well-engineered, with a genuinely interesting route-equivalence
idea. Its evidence is controlled-only, which caps its venue. Recommended path: either (i) submit now as a
registered report / tool paper with the controlled demonstration and the planned natural study, or (ii)
complete the natural study before a full journal submission.
