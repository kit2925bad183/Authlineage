# Annotation guidelines v0.1 (Gate G3) — DRAFT, not yet piloted

Two authors annotate **independently** (no discussion until both files are submitted), blind to any
AuthLineage score or verdict. A third author adjudicates disagreements. Every label records the
annotator ID, minutes spent and the evidence consulted.

## Task 1 — Route correspondence (pair = fixed route q* in release r_f, candidate route q' in release r')

Evidence allowed: handler source code at both releases, ORM/database writes, URL configuration,
docs/changelog. **Not allowed:** AuthLineage output, attack results.

| Label | Use when |
|---|---|
| **SAME_OP** | q' performs the same operation on the same resource type as q*: same kind (read/list/create/update/delete/action), same target model, same state change (columns/transition class). Includes renamed paths, renamed parameters, version prefixes, duplicates in another controller, bulk/batch forms that include the single object, nested forms under a parent. |
| **DIFFERENT_OP** | Different resource type, or a different operation on the same resource (edit vs archive vs share vs delete; read vs export-with-side-effect), or same path with a different method doing something else. |
| **CANNOT_TELL** | The code cannot be understood well enough (dynamic dispatch, missing source, generated code), or SAME/DIFFERENT depends on configuration you cannot see. Write one sentence explaining why. |

Edge rules: (1) a bulk route is SAME_OP only if it can act on exactly the single object; (2) soft-delete
and hard-delete of the same model are SAME_OP for a delete fix; (3) a route that copies an object
(duplicate/clone) is DIFFERENT_OP from a read; (4) if q' calls the same service function as q* with the
same arguments, that is strong SAME_OP evidence but not sufficient alone — check what else q' does.

## Task 2 — Intent of an observed relaxation (a flip-set class allowed again in r')

Sources allowed: everything in Task 1 plus issues, pull requests, release notes, changelogs, follow-up
advisories, maintainer statements. Record a URL for every source used.

| Label | Use when |
|---|---|
| **REGRESSION** | A later fix/advisory restored the denial; OR the relaxation is localized (only some equivalent routes) or removes the fix's guard, and no plausible documented rationale exists. |
| **INTENDED** | An explicit maintainer statement or merged design decision says this class should now have access (docs/release notes **and** a test or PR discussion). A commit message alone is **not** enough. |
| **UNCERTAIN** | Evidence conflicts, or only one weak source suggests intent, or nothing decides either way. |

(INSUFFICIENT is not hand-labelled; it is defined mechanically by the tool when the observation itself
is not established.)

## Agreement and procedure

1. Pilot: 20 pairs for Task 1 and up to 20 relaxations for Task 2 (fewer if fewer exist), sampled from
   dev-split repositories only.
2. Compute Cohen's κ with `scripts/kappa.py` (Task 1 on pairs both labelled SAME/DIFFERENT; report the
   CANNOT_TELL rate separately; Task 2 on the three labels).
3. Target κ ≥ 0.6. If lower: discuss disagreements, revise these guidelines (new version number), and
   run a **new** pilot on **new** cases. Never relabel the same pilot cases to raise κ.
4. Store raw label files unchanged in `benchmarks/annotations/pilot_v<N>/annotator_<ID>.csv`.
