# Dataset provenance and licensing (Gate G1)

Status date: 2026-11-21. Checked by: AuthLineage tooling (Claude-assisted); **every entry still needs
confirmation by one of the authors** before it is relied on in the paper.

## 1. Seed datasets

| | ABSENTIA BAC-Bench | BAC-BENCH (Liu et al., BAC repair) |
|---|---|---|
| Repository | https://github.com/avduarte333/Absentia | https://github.com/TianMaXingK/BAC-BENCH |
| Pinned commit | `80e30361ebe3d6a779886ecb42a8ecbe7e75a561` | `7a0022e2ccf1fe103adf2d7c9b2847dada6b930a` |
| Licence | **No licence file found** (LICENSE, LICENSE.md, LICENSE.txt absent; READMEs state no licence) | **No licence file found**; README asks users to cite arXiv:2610.34290 |
| Content used | `data/instances.csv`, `data/authz_instances.jsonl` (30 advisories, 25 apps; vulnerable + fixed commits, affected routes) | README only so far (46 vulnerabilities, Docker sandboxes on Google Drive, `poc.py` validators) |
| How AuthLineage uses it | Read-only seed list. Files are fetched by `scripts/fetch_seed_metadata.py` into the git-ignored `benchmarks/metadata/_cache/`, with SHA-256 recorded in `_cache/fetch_record.json` | Planned: independent witness validation on overlapping cases (stretch goal). Nothing downloaded beyond the README |
| Redistribution | **Not permitted** without a licence: AuthLineage commits no copy of these files | Same |
| Permission request | Draft in `docs/permission_requests/absentia.md` — **NOT SENT** (must be sent by an author) | Draft in `docs/permission_requests/liu_bac_bench.md` — **NOT SENT** |
| Unresolved | Licence / permission to use and to publish derived annotations | Licence / permission; Google Drive sandbox terms not yet read |

Fetched file hashes (pinned commit):

| File | SHA-256 |
|---|---|
| absentia `data/instances.csv` | `5697a2348a005ba4884c77dfb02c9bcd2a36831b9578ba196fb2126e3375b871` |
| absentia `data/authz_instances.jsonl` | `c630f6c4b2b576ac893797a5d3ca4a3df93aa4e22f83d20226080ba748a58607` |
| absentia `data/README.md` | `a3e8bc9ad22793182999c9c52acc415ec7f804d5d733de1b9a12ec151116bdd0` |
| liu `README.md` | `d4091915632aa42f9947a17e8efea66fb86d46a46f15561fc263c9e6b3534b48` |

**Rule until permission is granted:** AuthLineage may use the public metadata privately for research and
cite/link it; derived per-advisory annotations are kept as our own records referencing advisory URLs and
commit hashes (facts), and the decision whether to publish them is deferred to the permission outcome.

## 2. Upstream application licences

Read at each advisory's **fixed commit** by `scripts/collect_upstream_licences.py`; full table with
licence-file URLs and SHA-256 in `benchmarks/metadata/upstream_licences.csv`. Labels are keyword
heuristics ("+other terms present; check" is expected for AGPL texts, which quote the GPL). The column
"confirmed" must be set to *yes* by an author after reading the licence.

| Repository | Fixed commit | File | Heuristic licence | Confirmed |
|---|---|---|---|---|
| actualbudget/actual | `9966c024cb75` | LICENSE.txt | MIT | no |
| aegra/aegra | `e1b2042254fd` | LICENSE | Apache-2.0 | no |
| askbot/askbot-devel | `3da3d75f3520` | LICENSE | GPL-3.0 | no |
| FlowiseAI/Flowise | `840d2ae14d25` | LICENSE.md | Apache-2.0 | no |
| frangoteam/FUXA | `3c945a03f994` | LICENSE | MIT | no |
| finos/git-proxy | `12fce21a18b8` | LICENSE | Apache-2.0 | no |
| indico/indico | `189b0c403610` | LICENSE | MIT | no |
| khoj-ai/khoj | `1b7ccd141d47` | LICENSE | AGPL-3.0 (+other terms present; check) | no |
| langflow-ai/langflow | `04b4af6e0f0d` | LICENSE | MIT | no |
| mlflow/mlflow | `005b959cacda` | LICENSE.txt | Apache-2.0 | no |
| n8n-io/n8n | `e5edc60e3449` | LICENSE.md | Sustainable Use License | no |
| open-webui/open-webui | `2e52ad8ff2f8` | LICENSE | BSD-3-Clause | no |
| outline/outline | `e8bafaa9f3c4` | LICENSE | Apache-2.0 (+other terms present; check) | no |
| parse-community/parse-server | `1c58ef787894` | LICENSE | Apache-2.0 | no |
| delmaredigital/payload-puck | `9148201c6bbf` | LICENSE | MIT | no |
| makeplane/plane | `ac11c3ef7939` | LICENSE.txt | AGPL-3.0 (+other terms present; check) | no |
| pretix/pretix | `4b5651862c57` | LICENSE | AGPL-3.0 (+other terms present; check) | no |
| lukevella/rallly | `99ba6533bca9` | LICENSE | AGPL-3.0 (+other terms present; check) | no |
| saltcorn/saltcorn | `5ce43b88c48e` | LICENSE | MIT | no |
| strapi/strapi | `0c6e0953ae1e` | LICENSE | MIT | no |
| withstudiocms/studiocms | `66b30b73e32a` | LICENSE | MIT | no |
| TandoorRecipes/recipes | `84fa837c5412` | LICENSE.md | AGPL-3.0 (+other terms present; check) | no |
| wagtail/wagtail | `01fd3477365a` | LICENSE | BSD-3-Clause | no |
| WeblateOrg/weblate | `84e56f496989` | LICENSE | AGPL-3.0 (+other terms present; check) | no |
| wger-project/wger | `e964328784e2` | LICENSE.txt | AGPL-3.0 (+other terms present; check) | no |

Notes: n8n uses the *Sustainable Use License* (source-available, not OSI open source) — check terms
before including it. Running unmodified upstream code locally for research is generally compatible with
the OSI licences listed; publishing modified builds of AGPL applications would trigger source-offer
obligations (AuthLineage does not plan to publish images).

## 3. Release artefacts used in Gate G2

Images are built **offline** from official PyPI release wheels (Linux x86_64, CPython 3.12) downloaded on
the host. Per-release wheel hashes: `experiments/logs/docker_feasibility/<app>-<version>.sha256`;
installed package list: `experiments/logs/docker_feasibility/<app>/<version>/pip_freeze.txt`.
Base image `authlineage/base:noble-py312` = Ubuntu 24.04 minbase built with debootstrap from
`https://archive.ubuntu.com/ubuntu` (log: `experiments/logs/docker_feasibility/base_debootstrap.log`),
because container registries are not reachable from the development sandbox.

## 4. Open items

- [ ] An author sends both permission requests and records the reply here (date, answer, terms).
- [ ] An author confirms every upstream licence (set `human_confirmed=yes`).
- [ ] Read the Google Drive sandbox terms of Liu et al.'s BAC-BENCH before downloading any sandbox.
