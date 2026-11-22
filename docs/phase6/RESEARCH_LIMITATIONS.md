# Policy Evolution Triage (PET) — Research Limitations

## 1. Overview

While AuthLineage's Policy Evolution Triage (PET) engine eliminates non-determinism, hallucinations, and probabilistic errors by avoiding machine learning and LLMs, empirical authorization triage exhibits inherent research limitations. This document records these limitations to preserve research integrity and guide future investigation.

---

## 2. Research Limitations

### 2.1 Dependence on Concrete Artifacts
The triage engine classifies intent solely based on verifiable software engineering artifacts:
- Git diffs and commit histories
- Test suites asserting HTTP status codes and response bodies
- Markdown / text release notes and changelogs

**Limitation**: If an organization maintains an intentional policy change entirely in external unlinked ticketing systems (e.g., Jira, Confluence, internal design meetings) without updating in-tree tests or documentation, AuthLineage will conservatively classify the relaxation as `UNCERTAIN` or `REGRESSION` (in lenient mode).

### 2.2 Semantic Disconnect in Documentation
AuthLineage verifies the existence and provenance of documentation referencing the relaxed endpoint, but rule-based string matching does not parse nuanced natural language syntax.

**Mitigation**: This limitation is precisely why Rule 4 enforces the **Corroboration Invariant**: documentation alone can never yield `INTENDED`. It must be paired with an executable test that programmatically confirms the new access level.

### 2.3 Single-Source Replication in Software Repositories
In many modern projects, GitHub release notes, `CHANGELOG.md`, and package manifests are generated automatically from git commit subjects. Treating these as independent corroborating sources would result in severe confirmation bias.

**Mitigation**: AuthLineage enforces the **Single-Source Collation Rule** ($\text{release\_note} \cup \text{changelog} \equiv 1$). However, if a project maintains duplicate markdown files under different directory paths with different names, manual review may still be required.

### 2.4 Environmental Flakiness & Non-Deterministic Handlers
If an application endpoint exhibits intermittent failures due to database deadlocks, network timeouts, or unseeded randomness, repeated probes may yield conflicting observations.

**Mitigation**: Rule 1 detects this condition via `observation_stable == False` and immediately halts triage with `INSUFFICIENT`, refusing to make a regression verdict on an unstable testbed.

---

## 3. Preserved Scientific Integrity Rules

1. **No Silent Upgrades**: Weak evidence (such as a commit message alone) is never promoted to strong intent.
2. **Precedence Invariance**: Evidence of a broken endpoint (`legit_control_ok == False`) always halts evaluation before anti-intent or regression rules can execute.
3. **Audit Trail Immutability**: Historical triage runs in the SQLite database are never overwritten or deleted during re-evaluations; a new run record with a linked `previous_triage_id` is generated.
