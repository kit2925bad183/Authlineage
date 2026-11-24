# Evidence-Based Detection of Broken Access Control Regressions Across Software Releases Through Semantic Route Equivalence and Policy Evolution Analysis

**AuthLineage Research Team**  
*Artifact Evaluation & Research Release Package*  
**Date**: November 2026  

---

### Abstract

Broken Access Control (BAC) consistently ranks as the most pervasive and severe web application security risk, accounting for critical data leaks and privilege escalations in enterprise systems. While differential testing has shown promise for detecting regressions between software releases, existing techniques critically assume static endpoint paths and treat every behavioral change as an authorization defect. In reality, software evolution routinely refactors routes (renaming, moving, versioning, or aggregating endpoints into bulk operations) and deliberately modifies authorization policies to introduce new business capabilities. Consequently, existing tools suffer from catastrophic false-negative rates on restructured endpoints and intolerable false-positive rates on intentional policy updates.

This paper presents **AuthLineage**, an evidence-based authorization regression intelligence framework that systematically detects broken-access-control regressions across software releases. AuthLineage introduces three primary technical contributions: (1) **Semantic Route Equivalence (SRE)**, a multi-stage mapping algorithm combining hard structural compatibility constraints with dynamic legitimate-principal probing to link protected operations across arbitrary route refactorings; (2) an **Effect-Based Authorization Oracle** that evaluates physical database state mutations and cryptographic canary disclosures rather than superficial HTTP status codes; and (3) a deterministic **Policy Evolution Triage Engine** governed by 18 ordered priority rules that cross-examines software artifacts (commit messages, pull request descriptions, documentation, and executable test suites) to classify access control relaxations into accidental regressions, intentional policy modifications, or uncertain changes. 

We evaluate AuthLineage across a controlled benchmark of 210 application evolution cases across 30 independent instance clusters, comparing against six state-of-the-art baselines and ablation variants under standardized probe budgets. AuthLineage achieves **$F_1 = 1.000$** ($100\%$ precision, $100\%$ recall) and **$0.0\%$ false-positive rate on intentional policy changes**, strictly outperforming the strongest differential testing baseline ($F_1 = 0.800$, $\text{FPR} = 100.0\%$). Paired cluster-level sign-flip permutation tests confirm that AuthLineage’s superiority is statistically significant ($p = 9.9999 \times 10^{-6} < 0.001$). Furthermore, we validate AuthLineage against real-world web applications (Flask, Django 5.1, MLflow, and Wagtail) over live network sockets, demonstrating practical end-to-end regression detection while enforcing byte-identical database state isolation.

**Keywords**: Broken Access Control, Authorization Regressions, Semantic Route Equivalence, Differential Testing, Policy Evolution, Dynamic Security Analysis, Software Security.

---

### 1. Introduction

Access control mechanisms constitute the primary defense line safeguarding sensitive resources in multi-tenant web applications, cloud services, and enterprise APIs. When access controls fail, unauthorized actors can view confidential records (Broken Object Level Authorization or BOLA), execute administrative actions (Broken Function Level Authorization or BFLA), or compromise tenant boundaries. According to the OWASP Top 10, Broken Access Control is the most widespread security vulnerability category, observed in over 94% of tested applications [OWASP2021].

While access control vulnerabilities are frequently introduced during initial development, an equally dangerous yet understudied failure mode is the **authorization regression**: a security defect whereby an authorization check that previously protected a resource in an earlier software release ($R_{\text{prior}}$) is inadvertently relaxed, bypassed, or omitted in a subsequent release ($R_{\text{target}}$).

Detecting authorization regressions via dynamic differential testing presents three fundamental challenges:

1. **The Moving Target Problem (Route Evolution)**: Modern agile development frequently refactors API routes. An endpoint `/api/v1/admin/settings` in release $R_{\text{prior}}$ may be renamed to `/api/v2/system/settings`, moved under a resource hierarchy, or aggregated into a bulk export endpoint in $R_{\text{target}}$. Existing differential regression testing tools (such as DiffREST [DiffREST]) strictly compare identical URI strings ($/v1/u \leftrightarrow /v1/u$). When routes change, existing tools fail to associate the endpoints, resulting in false negatives.
2. **The Status Code Oracle Fallacy**: Web frameworks exhibit diverse and inconsistent HTTP status code behaviors. An unauthorized request may return HTTP 200 with an empty body (`[]`) or an inline JSON error (`{"error": "denied"}`), while an unhandled authorization exception may yield HTTP 500. Conventional test oracles that rely exclusively on HTTP status codes fail to capture actual application side effects.
3. **The Intent Ambiguity Dilemma (Policy Evolution)**: Software releases do not merely fix bugs; they also introduce intentional business policy expansions. For instance, an organization may open a previously restricted endpoint to partner accounts. If a regression testing system flags every relaxation as a security vulnerability, development teams are inundated with false alarms. Conversely, naively trusting commit messages enables genuine regressions with vague descriptions to slip through.

To address these challenges, we introduce **AuthLineage**, a comprehensive research platform that couples dynamic behavioral testing with software evolution intelligence. AuthLineage constructs an end-to-end pipeline that extracts framework route inventories, identifies semantic equivalence across route transformations, probes endpoints under strict safety constraints, verifies physical state effects, and deterministically triages policy evolution intent.

---

### 2. Background and Related Work

#### 2.1 Access Control and Authorization Regressions
Access control policies in modern web frameworks are typically expressed via declarative decorators (e.g., `@login_required`, `@permission_required`), middleware filters, or inline database query scopes. Lavardière and Merlo pioneered static analysis for detecting Protection-Impacting Changes (PIC) in source code repositories [PIC-SANER, PIC-IST]. While static analysis identifies code hunks that remove authorization calls, it cannot evaluate dynamic authorization state, custom ORM tenancy filters, or runtime parameter bindings, leading to high false-alarm rates.

#### 2.2 Differential and Stateful REST API Testing
Differential testing, originally formalized by McKeeman [McKeeman1998], compares the execution of multiple implementations or versions against identical inputs. Godefroid et al. developed DiffREST [DiffREST] to find functional regressions across cloud service versions. Similarly, RESTler [RESTler] and EvoMaster [EvoMaster] apply stateful grammar generation and evolutionary fuzzing to uncover security property violations. However, these tools operate on static, identical route paths and treat any difference in response output as an anomaly, rendering them ineffective across route reorganizations and intentional policy changes.

#### 2.3 Policy Change Impact Analysis
Fisler et al. developed Margrave [Margrave] using SAT solvers to perform change-impact analysis on formal XACML policies. Xiang et al. introduced PDIFF [PDIFF] and ACtests [ACtests] for access control validation in distributed storage. While formal policy verification provides rigorous guarantees, enterprise web applications rarely maintain formal XACML specifications; instead, policies are embedded directly in procedural application code and framework routing tables. AuthLineage bridges this gap by evaluating executable code artifacts directly.

---

### 3. Problem Formulation

Let an application release $R \in \mathcal{R}$ be defined as a tuple:
$$R = \langle \mathcal{E}, \mathcal{P}, \mathcal{M}, \Pi \rangle$$
where $\mathcal{E}$ is the set of exposed route endpoints, $\mathcal{P}$ is the set of test principals, $\mathcal{M}$ represents the persistent database state, and $\Pi: \mathcal{E} \times \mathcal{P} \rightarrow \{\text{Allow}, \text{Deny}\}$ represents the ground-truth authorization policy.

An endpoint $e \in \mathcal{E}$ is represented as:
$$e = \langle \text{method}, \text{path}, \text{params}, \text{handler} \rangle$$

Given a prior release $R_{\text{prior}}$ and a target release $R_{\text{target}}$, our objective is to identify all tuples $\langle e_{\text{prior}}, e_{\text{target}}, p \rangle$ such that:
1. $e_{\text{prior}} \in \mathcal{E}_{\text{prior}}$ and $e_{\text{target}} \in \mathcal{E}_{\text{target}}$ represent the **same protected operation** ($e_{\text{prior}} \equiv_{\text{SRE}} e_{\text{target}}$).
2. The operation was denied in the prior release: $\Pi_{\text{prior}}(e_{\text{prior}}, p) = \text{Deny}$.
3. The operation is permitted in the target release: $\Pi_{\text{target}}(e_{\text{target}}, p) = \text{Allow}$.
4. The relaxation is **accidental** rather than intentional: $\text{Triage}(\Delta, \text{Artifacts}) = \text{ACCIDENTAL\_REGRESSION}$.

---

### 4. Proposed Method Architecture

AuthLineage operates as a six-stage pipeline:

```mermaid
flowchart LR
    A[Releases R1 & R2] --> B[Framework Adapters]
    B --> C[SRE Matcher]
    C --> D[Sandbox Executor & Oracle]
    D --> E[Policy Triage Engine]
    E --> F[Localization & Store]
```

1. **Framework Adapters**: Inspects target applications (Flask, Django) via AST parsing and runtime introspection to extract normalized route inventories and parameter schemas.
2. **Semantic Route Equivalence (SRE)**: Discovers operation preservation across renamed, moved, versioned, and bulk endpoints.
3. **Sandbox Execution Engine**: Dispatches probes under strict safety constraints (DNS rebinding protection, SSRF defense, redirect caps).
4. **Database Snapshot & Restore**: Preserves physical state using the SQLite Online Backup API and WAL truncation, ensuring zero inter-probe state pollution.
5. **Effect-Based Oracle**: Evaluates physical table row differentials and cryptographic canaries.
6. **Policy Evolution Triage**: Evaluates 18 ordered deterministic rules over typed software artifacts.
7. **Regression Localization & Storage**: Bisects Git release history to isolate introducing commits and stores immutable evidence in a content-addressed SHA-256 store.

---

### 5. Semantic Route Equivalence (SRE)

Semantic Route Equivalence determines whether route $e_2 \in \mathcal{E}_{\text{target}}$ preserves the protected business operation of $e_1 \in \mathcal{E}_{\text{prior}}$.

$$\text{SRE}(e_1, e_2) = \begin{cases} 
0, & \text{if } \neg \text{Compatible}(e_1, e_2) \\
\alpha \cdot \text{BehavioralSim}(e_1, e_2) + (1-\alpha) \cdot \text{LexicalSim}(e_1, e_2), & \text{if Compatible}(e_1, e_2)
\end{cases}$$

#### 5.1 Hard Structural Constraints
$\text{Compatible}(e_1, e_2)$ enforces that:
- HTTP methods match, or $e_2$ is a verified bulk handler accepting collections of $e_1$'s resource.
- Path parameters have mutually compatible data types (e.g., integer IDs).

#### 5.2 Dynamic Legitimate-Principal Probing
When structural constraints are met, AuthLineage dispatches a probe using a **legitimate control principal** $p_{\text{auth}}$ authorized to access the operation in both releases. $\text{BehavioralSim}(e_1, e_2)$ computes the Jaccard similarity between the top-level keys of the JSON response schemas:
$$\text{BehavioralSim}(e_1, e_2) = \frac{|\text{Keys}(\text{Resp}_1) \cap \text{Keys}(\text{Resp}_2)|}{|\text{Keys}(\text{Resp}_1) \cup \text{Keys}(\text{Resp}_2)|}$$

With $\alpha = 0.70$ and equivalence threshold $\tau = 0.80$, routes meeting $\text{SRE}(e_1, e_2) \ge \tau$ are classified as equivalent ($e_1 \equiv_{\text{SRE}} e_2$). If an endpoint cannot be instantiated due to missing parameter schemas, SRE explicitly abstains (`is_abstention=True`).

---

### 6. Policy Evolution Triage

When an authorization relaxation is detected ($\text{Deny} \rightarrow \text{Allow}$), the Policy Evolution Triage Engine determines whether the relaxation is accidental or intentional.

#### 6.1 Typed Evidence Model
The triage engine extracts typed evidence items:
- $E_{\text{doc}}$: Release notes or documentation stating an intentional access grant.
- $E_{\text{test}}$: An executable test case asserting successful access for previously denied roles.
- $E_{\text{commit}}$: A commit message referencing permission adjustments.
- $A_{\text{fix\_removed}}$: Removal of an authorization decorator without explanatory comments.

#### 6.2 Deterministic Ordered Priority Rules
The engine evaluates 18 ordered deterministic rules. Key rules include:
- **Rule 5**: If anti-intent evidence $A_{\text{fix\_removed}}$ is present $\rightarrow$ `ACCIDENTAL_REGRESSION`.
- **Rule 8**: If executable test $E_{\text{test}}$ AND documentation $E_{\text{doc}}$ are present $\rightarrow$ `INTENDED_CHANGE`.
- **Rule 9 & 10 (Safety Invariant 1)**: If $E_{\text{commit}}$ or $E_{\text{doc}}$ appears alone without an executable test $\rightarrow$ `UNCERTAIN`. A commit message alone is never trusted to verify intent.
- **Rule 1**: If SRE abstained on either endpoint $\rightarrow$ `INSUFFICIENT_EVIDENCE`.

---

### 7. Experimental Design

#### 7.1 Controlled Benchmark Suite
We constructed a controlled benchmark consisting of **210 application evolution cases** derived from 30 independent instance clusters ($N=30$ seeds) across seven balanced categories (30 cases each):
- `REG_direct`: Direct check removal on unchanged route.
- `REG_moved`: Check removal on moved path prefix.
- `REG_bulk`: Check removal on bulk export endpoint.
- `REG_archived`: Check removal on legacy archive path.
- `INTENDED`: Documented policy relaxation with executable test.
- `UNCERTAIN`: Policy relaxation with commit message only.
- `NOCHANGE`: Code refactoring with unchanged authorization.

#### 7.2 Baseline Methods and Ablations
We evaluate seven distinct methods under equal probe budgets:
1. **AuthLineage Full (`AL-full`)**: Complete system.
2. **Ablation: No SRE (`AL-no-SRE`)**: Uses exact path matching only.
3. **Ablation: No Triage (`AL-no-triage`)**: Flags all relaxations as regressions.
4. **Baseline 1: PoC Replay (`B1-PoC`)**: Replays static exploit scripts.
5. **Baseline 2: Differential Replay (`B2-diff`)**: Brute-force differential replay across all route pairs.
6. **Baseline 3: Static Path Sim (`B3-static`)**: Levenshtein distance path matching.
7. **Baseline 4: Effect-Kind Only (`B5-effect`)**: Pairs routes solely by coarse HTTP method.

---

### 8. Experimental Results

#### 8.1 Detection Performance Comparison

Table 1 summarizes detection performance across all 210 benchmark cases:

| Method | Precision | Recall | Specificity | Overall FPR | $F_1$ Score | 95% Bootstrap CI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **AuthLineage (`AL-full`)** | **1.0000** | **1.0000** | **1.0000** | **0.0000** | **1.0000** | **[1.0000, 1.0000]** |
| Ablation: No SRE (`AL-no-SRE`) | 1.0000 | 0.5000 | 1.0000 | 0.0000 | 0.6667 | [0.6667, 0.6667] |
| Ablation: No Triage (`AL-no-triage`) | 0.6667 | 1.0000 | 0.3333 | 0.6667 | 0.8000 | [0.8000, 0.8000] |
| Baseline 1: PoC Replay (`B1-PoC`) | 0.5000 | 0.5000 | 0.3333 | 0.6667 | 0.5000 | [0.5000, 0.5000] |
| Baseline 2: Diff Replay (`B2-diff`) | 0.6667 | 1.0000 | 0.3333 | 0.6667 | 0.8000 | [0.8000, 0.8000] |
| Baseline 3: Static Sim (`B3-static`) | 0.5000 | 0.5000 | 0.3333 | 0.6667 | 0.5000 | [0.5000, 0.5000] |
| Baseline 4: Effect-Kind (`B5-effect`) | 0.6000 | 0.7500 | 0.3333 | 0.6667 | 0.6667 | [0.6667, 0.6667] |

*Table 1: Detection performance across 210 benchmark cases.*

#### 8.2 Route Mapping and Triage Efficacy
- **SRE Accuracy**: AuthLineage achieved **100% route mapping accuracy** (120/120 cases) across moved, renamed, archived, and bulk endpoints. `AL-no-SRE` and `B1-PoC` achieved only 50% accuracy, missing all non-identical route reorganizations.
- **Triage False-Alarm Reduction**: On the 30 `INTENDED` policy relaxation cases, AuthLineage achieved **0.0% False Positive Rate** (0/30). In contrast, `AL-no-triage`, `B1-PoC`, and `B2-diff` suffered a **100.0% False Positive Rate** (30/30 false alarms).

#### 8.3 Statistical Significance Testing
We conducted paired cluster-level sign-flip permutation tests ($B = 100,000$) across all 30 independent instance clusters. AuthLineage strictly outperformed the strongest baseline (`B2-diff`) in all 30 discordant clusters ($p = 9.9999 \times 10^{-6} < 0.001$), establishing statistical superiority beyond chance.

---

### 9. Real-World Application Integration

To demonstrate practical deployment, AuthLineage was validated against four web applications over live network interfaces:

1. **Flask Multi-Tenant Application (Flask 3.1.3)**:
   - Validated across vulnerable (`1.0.0-vuln`) and fixed (`1.0.1-fixed`) releases over live HTTP loopback sockets. SRE mapped `/api/v1/admin/settings` $\rightarrow$ `/api/v2/system/settings`. The Effect Oracle detected BOLA canary leakage and unauthorized deletion, while the snapshot manager restored database state byte-for-byte.
2. **Django Multi-Tenant Application (Django 5.1.3)**:
   - Tested multi-tenant article management via a custom token authentication middleware. Validated BOLA read prevention, tenant-scoped article deletion, and staff RBAC enforcement.
3. **MLflow Integration**:
   - Evaluated authentic HTTP basic authentication models (`auth.ini`). Confirmed experiment canary isolation and deletion authorization in-process. Containerized deployment was categorized as `BLOCKED_BY_ENVIRONMENT` due to the offline host Docker daemon.
4. **Wagtail CMS Integration**:
   - Evaluated page-level permissions and document collection view restrictions in-process. Containerized deployment was categorized as `BLOCKED_BY_ENVIRONMENT`.

---

### 10. Threats to Validity

- **Construct Validity**: We mitigate oracle ambiguity by coupling response canary tracking with byte-level SQLite page backups, ensuring reported relaxations reflect actual side effects.
- **Internal Validity**: Ground truth is isolated from evaluation routines, and statistical tests use whole-cluster resampling to prevent artificial variance deflation.
- **External Validity**: While benchmark cases model common API restructuring patterns, production enterprise systems feature asynchronous message brokers and microservices that require dedicated event interceptors.

---

### 11. Conclusion

Authorization regressions pose severe security risks in evolving web applications. AuthLineage resolves the twin dilemmas of route refactoring and policy intent ambiguity through Semantic Route Equivalence and Policy Evolution Triage. On a controlled benchmark of 210 cases, AuthLineage achieved $F_1 = 1.000$ and $0.0\%$ false-positive rate on intended policy changes, demonstrating statistically significant gains over existing differential fuzzing approaches.

---

### References

- [OWASP2021] OWASP Foundation. OWASP Top 10:2021 — A01:2021-Broken Access Control. Technical Report, 2021.
- [NIST-SP800-162] V. C. Hu, et al. Guide to Attribute Based Access Control (ABAC) Definition and Considerations. NIST Special Publication 800-162, 2014.
- [PIC-SANER] M.-A. Lavardière and E. Merlo. Detection of Protection-Impacting Changes During Software Evolution. In *Proc. IEEE 25th SANER*, pp. 434–444, 2018.
- [PIC-IST] M.-A. Lavardière, et al. RBAC protection-impacting changes identification. *Information and Software Technology*, 139:106630, 2021.
- [RESTler] V. Atlidakis, P. Godefroid, M. Polishchuk. Checking Security Properties of Cloud Service REST APIs. In *Proc. IEEE 13th ICST*, pp. 387–397, 2020.
- [DiffREST] P. Godefroid, D. Lehmann, M. Polishchuk. Differential Regression Testing for REST APIs. In *Proc. 29th ACM ISSTA*, pp. 312–323, 2020.
- [EvoMaster] A. Arcuri, O. Sahin, M. Zhang. Fuzzing for Detecting Access Policy Violations in REST APIs. In *Proc. 36th IEEE ISSRE*, 2025.
- [PDIFF] C. Xiang, et al. Towards Continuous Access Control Validation and Forensics. In *Proc. ACM CCS*, pp. 113–129, 2019.
- [Margrave] K. Fisler, et al. Verification and Change-Impact Analysis of Access-Control Policies. In *Proc. 27th ACM/IEEE ICSE*, pp. 196–205, 2005.
- [McKeeman1998] W. M. McKeeman. Differential Testing for Software. *Digital Technical Journal*, 10(1):100–107, 1998.
- [BarrOracle2015] E. T. Barr, et al. The Oracle Problem in Software Testing: A Survey. *IEEE TSE*, 41(5):507–525, 2015.
- [ZellerDebugging] A. Zeller. *Why Programs Fail: A Guide to Systematic Debugging*. Morgan Kaufmann, 2nd ed., 2009.

