# Benchmark schema

Each case record (`benchmarks/controlled/cases.json`):

| field | type | meaning |
|---|---|---|
| case_id | string | `<category>#<seed>` |
| category | string | one of REG_direct, REG_moved, REG_bulk, REG_archived, INTENDED, UNCERTAIN, NOCHANGE |
| seed | int | instance cluster id (0–29) |
| target_id | string | the object the witness targets |
| is_regression | bool | ground truth: a genuine (unintended) regression exists |
| triage_label | string | ground-truth 4-class label |
| reg_route | string/null | the later-release route carrying the regression, or null |
| later_spec | object | the injected later-release behaviour |
| evidence | object | evidence pack (fix-hunk/doc/test/consistency signals) |
| origin | string | "semi-synthetic" (natural cases would be "natural") |

Per-case predictions (`experiments/results/controlled/per_case.json`) add, per method, an object
`{reg: bool, triage: str, route: str|null, mapping_outcome: str}`.
