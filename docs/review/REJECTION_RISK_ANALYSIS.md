# Rejection-risk analysis

| # | Issue | Severity | Status in manuscript |
|---|---|---|---|
| 1 | Synthetic/controlled-only evaluation; no natural real-world results | **Critical** | Disclosed as the central limitation and future work; caps venue choice |
| 2 | Perfect scores on a self-designed benchmark look like over-fitting the demonstration | **Major** | Explicitly framed as designed-behaviour demonstration, not accuracy |
| 3 | Prior-art / patent search incomplete; novelty of SRE provisional | **Major** | Stated; novelty called provisional |
| 4 | Single framework end-to-end (adapters run on real apps but detection not run there) | **Major** | Disclosed; multi-framework not claimed |
| 5 | Statistical power: degenerate CIs from deterministic controlled cases | Major | Disclosed; no real-world inference claimed |
| 6 | Annotation agreement (κ) not yet measured | Minor (for controlled) / Critical (for natural) | Natural study gated on κ ≥ 0.6 |
| 7 | No artifact badge yet | Minor | Full artifact released; reproducible |
| 8 | Title drift ("invariants" vs "route equivalence") | Editorial | Title chosen to match actual contributions; noted |

**Bottom line:** For a top-tier full journal (TSE/TOSEM/TDSC), issues 1–2 are rejection-level without the
natural study. For a tool/short/registered-report venue or a solid applied venue, the honest controlled
demonstration plus released artifact is viable.
