# Phase 7: Regression Localization Architecture & Design

## 1. Overview and Problem Formulation

In authorization regression detection, discovering that a release is vulnerable is necessary but insufficient for remediation. Engineers and security researchers require **localization**: identifying the exact release, commit, or transition in a release sequence where an authorization invariant was broken.

Formally, given:
- An ordered release sequence \( R = (r_0, r_1, \dots, r_{n-1}) \) sorted chronologically or topologically by version/commit.
- A witness authorization request \( w \).
- An effect oracle \( \mathcal{O}(r_i, w) \in \{\text{DENIED}, \text{ALLOWED}, \text{ERROR}, \text{INCONCLUSIVE}\} \).
- Reference boundary conditions: \( r_{\text{fixed}} \) where \( \mathcal{O}(r_{\text{fixed}}, w) = \text{DENIED} \) (safe baseline), and \( r_{\text{vuln}} \) where \( \mathcal{O}(r_{\text{vuln}}, w) = \text{ALLOWED} \) (regressed target).

The localization goal is to find the transition index \( k \) such that:
\[
\mathcal{O}(r_{k-1}, w) = \text{DENIED} \quad \text{and} \quad \mathcal{O}(r_k, w) = \text{ALLOWED}
\]
Release \( r_k \) is defined as the **First Regressed Release**.

---

## 2. Unbuildable Releases & Ambiguous Intervals

In real-world software engineering repositories, arbitrary past commits may fail to build, fail dependency installation, or suffer environmental decay. Previous academic tools frequently either:
1. Crash when encountering unbuildable commits.
2. Fabricate or assume a transition release by guessing.

AuthLineage strictly rejects fabrication through a formal **Ambiguous Range** policy:
- When a bisection or search step encounters an unbuildable release \( r_u \), it searches adjacent buildable candidates without advancing its certainty bounds beyond what was empirically verified.
- If unbuildable releases exist strictly between the highest buildable release observed `DENIED` (\( r_{\text{lower}} \)) and the lowest buildable release observed `ALLOWED` (\( r_{\text{upper}} \)), the system reports:
  - **Outcome**: `AMBIGUOUS_RANGE`
  - **Bounds**: \([r_{\text{lower}}, r_{\text{upper}}]\)
  - **Unbuildable Releases**: Explicit list of unbuildable releases within the interval.
  - **Certainty**: Acknowledges that mathematically, any commit in the unbuildable interval could have introduced the regression.

---

## 3. Localization Algorithms

### 3.1 Bisection Localization (`BisectionLocalizationStrategy`)
- Operates in \( O(\log n) \) oracle evaluations.
- Evaluates the midpoint \( m = \lfloor (lo + hi) / 2 \rfloor \).
- If \( r_m \) is unbuildable, expands outward to the nearest buildable release within \((lo, hi)\).
- Maintains invariant:
  - \( lo \): Latest release confirmed `DENIED`.
  - \( hi \): Earliest release confirmed `ALLOWED`.
- Terminates when \( lo + 1 = hi \):
  - If \( hi - lo = 1 \): Exact regression localized at \( r_{hi} \) (`LOCALIZED`).
  - If \( hi - lo > 1 \) due to unbuildable releases between them: `AMBIGUOUS_RANGE`.

### 3.2 Linear Verification Strategy (`LinearLocalizationStrategy`)
- Performs sequential \( O(n) \) evaluation across all candidate releases.
- Primarily used for dense auditing, debugging, or validation of bisection results.

---

## 4. Typed Domain Models

All inputs, observations, and outputs are strictly typed in `authlineage.localization.models`:
- `AuthorizationState`: `DENIED`, `ALLOWED`, `ERROR`, `UNBUILDABLE`, `INCONCLUSIVE`, `UNTESTED`.
- `TransitionKind`: `INITIAL_DENIED`, `REGRESSION_ALLOWED`, `PERSISTENT_ALLOWED`, `UNBUILDABLE_GAP`, `INCONCLUSIVE_GAP`.
- `LocalizationOutcome`: `LOCALIZED`, `AMBIGUOUS_RANGE`, `NO_REGRESSION_OBSERVED`, `INSUFFICIENT_OBSERVATIONS`.
- `ReleaseObservation`: Immutable record of release metadata, evaluated state, HTTP status, effect summary, build status, and execution duration.
- `LocalizationResult`: Complete audit trail containing `outcome`, `first_regressed_release`, `last_safe_release`, `ambiguous_interval`, `observations`, `evaluations_performed`, `releases_skipped`, `reasoning_trace`, and cryptographic `fingerprint_sha256`.

