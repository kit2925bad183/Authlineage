# Phase 7: Research Limitations & Threats to Validity

## 1. Controlled vs. Natural Datasets

### Controlled (Semi-Synthetic) Evaluation
The experimental evaluation reported in `experiments/results/controlled/` is a **controlled, multi-tenant benchmark suite** where labels are established **by mathematical construction**.
- **Strengths**: Guarantees zero label noise, enables rigorous ablation testing of isolated algorithmic components (SRE, Triage, Oracles), provides ground truth that does not rely on subjective human annotation, and allows deterministic replication.
- **Threats to Validity**: Controlled instances do not capture the full, idiosyncratic variety of real-world enterprise codebases (e.g. custom RPC layers, dynamic meta-programming, heavily obfuscated route decorators). It does not represent empirical prevalence of authorization regressions across open-source ecosystems.

---

## 2. Unbuildable Release Resolution

The bisection engine's handling of unbuildable releases prioritizes **honesty over false precision**:
- When unbuildable commits occur in the transition interval, AuthLineage reports `AMBIGUOUS_RANGE` with the tightest verified bounds.
- **Limitation**: In long histories with significant build decay (e.g. 50 consecutive broken commits due to dead upstream package repositories), the ambiguous interval will encompass all 50 commits. The tool cannot divine which commit broke authorization without being able to run an oracle on the code or relying on heuristic git diff analysis.

---

## 3. Probe Budget Fairness

- Baselines are allocated a uniform probe budget (\( \le 50 \) requests per case).
- **Limitation**: In extremely large applications with thousands of routes, brute-force differential replay (`differential_replay_all_routes`) is severely limited by probe exhaustion. This reflects practical operational constraints (rate limits, execution time) in real security CI/CD environments.

---

## 4. Policy Intent Corroboration

The Policy Evolution Triage engine relies on observable artifacts: commit messages, issue tracker tags, PR discussions, and test suite changes.
- **Limitation**: If a developer intentionally removes an authorization check but writes no commit message, adds no tests, and includes no documentation, AuthLineage will conservatively classify the relaxation as `UNCERTAIN` or `ACCIDENTAL_REGRESSION`. AuthLineage treats uncorroborated privilege expansion as a security risk by design.

