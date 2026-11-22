# AuthLineage (research system) — Phase 5, Stage 1

AuthLineage re-checks disclosed broken-access-control fixes against **later releases** of the same web
application. **Current state: Stage 1 only.** The research modules (route matching, triage, oracle, …)
are **not implemented yet**. Status of every item is in `docs/STAGE1_REPORT.md`.

| What exists now | Status |
|---|---|
| `scripts/analyse_clustered.py` — cluster-aware re-analysis of the synthetic pilot | IMPLEMENTED, TESTED |
| `scripts/fetch_seed_metadata.py`, `scripts/collect_upstream_licences.py` — dataset provenance | IMPLEMENTED, RUN |
| `scripts/docker_feasibility.py` + `docker/recipes/` — Gate G2 builds | IMPLEMENTED, RUN (see report) |
| `scripts/kappa.py` + `docs/ANNOTATION_GUIDELINES.md` — Gate G3 tooling | IMPLEMENTED, TESTED; pilot PENDING (needs two human annotators) |
| `exp/` — original pilot (unchanged; verified by `exp/PILOT_ORIGINALS.sha256`) | PRESERVED |

## Setup on Windows (VS Code) — step by step

1. **Install tools** (once):
   - Python **3.12 or 3.13** from python.org (tick "Add python.exe to PATH").
   - Git for Windows (git-scm.com).
   - Docker Desktop (docker.com) with the **WSL 2** backend; start it and wait until it says "running".
   - Visual Studio Code with the *Python* extension.
2. **Get the code**: open *PowerShell*, then
   ```powershell
   cd $HOME\Documents
   git clone <your-private-repo-url> AUTHLINEAGE   # or copy the folder you received
   cd AUTHLINEAGE
   code .
   ```
3. **Create the virtual environment** (in the VS Code terminal, PowerShell):
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1        # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
   In VS Code: *Ctrl+Shift+P → Python: Select Interpreter → .venv*.
4. **Run the tests**:
   ```powershell
   python -m pytest -q
   ```
5. **Re-run the clustered pilot analysis** (refuses to run if the input file changed):
   ```powershell
   python scripts\analyse_clustered.py
   ```
   Outputs: `exp\results\clustered\`. The original results are never modified.
6. **Docker feasibility (Gate G2)** — Docker Desktop must be running. On a normal internet connection you
   do not need the custom base image; use the official one:
   ```powershell
   # 1) download release wheels (Linux, CPython 3.12) into a local wheelhouse  (use Git Bash or WSL for .sh)
   bash scripts/prepare_wheelhouse.sh ../work/wheelhouse "mlflow[auth]==3.10.1" wagtail==6.3.5
   # 2) edit experiments/configurations/g2_docker_feasibility.yaml: base_image: python:3.12-slim
   # 3) run
   python scripts\docker_feasibility.py
   ```
   Note: the recipes were tested only with the locally built `authlineage/base:noble-py312` image (Docker Hub
   is unreachable in our build sandbox). Using `python:3.12-slim` is expected to work but is **NOT TESTED**.

Linux/macOS: same steps with `python3 -m venv .venv` and `source .venv/bin/activate`.

## Safety

Read `SECURITY.md` before running anything that sends requests. Never point AuthLineage at a system you
do not own; application containers run on an `--internal` Docker network without outbound access.

## Data and licences

See `docs/DATASET_PROVENANCE.md`. The two BAC benchmark repositories have **no licence**; their files are
fetched only into a git-ignored local cache and are not redistributed. Permission requests are drafted in
`docs/permission_requests/` and are **not yet sent**.

## Corrections

`ERRATA.md` (project level) and `exp/ERRATA.md` (pilot).
