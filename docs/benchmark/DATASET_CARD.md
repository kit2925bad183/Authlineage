# Dataset card — AUTHLINEAGE-Bench (controlled portion v0.1.0)

**Summary.** 210 controlled (semi-synthetic) authorization-regression cases across releases of one
generated multi-tenant web application, with ground-truth labels known by construction.

- **Origin:** semi-synthetic (category B/C/D). **No natural real-world cases in this release** (PENDING).
- **Intended use:** measuring whether a method detects authorization regressions and separates them from
  intended policy changes; component ablations. **Not** for claims about real-world prevalence/accuracy.
- **Cases:** 120 regression, 90 non-regression (7 categories × 30 instances).
- **Labels:** REGRESSION / INTENDED / UNCERTAIN / NO_RELAXATION (triage); SAME/DIFFERENT_OPERATION (routes).
- **Clustering:** instance seed (0–29), independent.
- **Splits:** dev seeds 0–8, test seeds 9–29; thresholds on dev only.
- **Known limitations:** single application substrate; single framework (Flask, in-process); labels by
  construction, not human annotation; cannot support external-validity claims. Real-world generalization
  is unverified and is future work.
- **Licence:** the generated data are produced by this repository's code; no third-party data included.
- **Maintainers:** Vishva G, Aboorvasri VV, Syam Rosario F A (KIT).
