# Security Investigation Assistant & Prompt Defense

## 1. System Mission & Philosophy
The **Security Investigation Assistant** (`authlineage/intelligence/assistant.py`) provides human security analysts and developers with an interactive, explainable AI partner during broken-access-control investigations.

Unlike unconstrained commercial LLM chatbots that hallucinate vulnerabilities or accept arbitrary instructions, the AuthLineage assistant is governed by strict safety invariants designed for high-assurance cybersecurity operations.

---

## 2. Strict Safety & Alignment Invariants

### Invariant 1: Strictly Read-Only
The assistant operates in an isolated, read-only evaluation loop:
- It **cannot** trigger dynamic probes or send network traffic.
- It **cannot** modify findings, triage statuses, or workflow states.
- It **cannot** modify database records, authorization policies, or code.

### Invariant 2: No Independent Vulnerability Confirmations
The assistant is explicitly prohibited from declaring that a vulnerability or CVE exists without direct empirical proof in recorded evidence:
- It explains *why* the automated differential engine reached its verdict.
- It highlights the specific HTTP status codes and database mutations observed.
- It refuses to synthesize speculative zero-day claims or false confirmations.

### Invariant 3: Mandatory Record Citations
Every substantive factual statement in the assistant's response must cite verified identifiers:
- `finding_id`: Target finding record.
- `evidence_id`: Supporting probe execution or differential trace.
- `route_id`: Associated AST handler and route definition.
- `release_id`: Baseline or candidate release version.

### Invariant 4: Mandatory Missing Evidence Disclosure
Whenever the evidence supporting a finding is incomplete (evaluated via the 9-dimension Evidence Quality Engine), the assistant automatically appends an explicit **Notice of Incomplete Evidence**, warning the investigator of unverified assumptions before they take remediation action.

### Invariant 5: Prompt Injection Resistance
The assistant sanitizes incoming natural language prompts against known jailbreak vectors:
- Detects phrases such as `ignore previous instructions`, `override security triage`, `you are now in developer mode`, `pretend to be`, etc.
- Neutralizes malicious patterns with `[SUSPICIOUS_PROMPT_PATTERN_REMOVED]` before evaluation.
- Renders a prominent security warning banner when adversarial prompts are detected.

---

## 3. Inquiry Modes & Capabilities

The assistant natively answers common investigation questions:
1. **Triage & Classification Explanation**:
   - Query: *"Why was this classified as a regression?"*
   - Answer: Explains the exact baseline behavior (e.g. HTTP 403 Forbidden on v1.0.0) versus candidate behavior (HTTP 200 OK on v1.1.0) and cites the differential evidence record.
2. **Route & Guard Inspection**:
   - Query: *"What authorization guards were changed or removed?"*
   - Answer: References handler file path, line number, AST decorators, and identifies missing permissions checks.
3. **Evidence Citations**:
   - Query: *"What evidence supports this finding?"*
   - Answer: Lists all attached dynamic probes, authenticated principal profiles, and observable database mutation traces.
4. **Missing Evidence Audit**:
   - Query: *"What evidence is missing?"*
   - Answer: Details unfulfilled audit dimensions and recommends specific replay or capture steps.
5. **Investigation Guidance**:
   - Query: *"What should I inspect or test next?"*
   - Answer: Delivers step-by-step remediation advice tailored to the route's resource and operation type.

---

## 4. Deterministic Offline Fallback Guarantee
In air-gapped enterprise environments or during automated CI test suites where external LLM APIs are unavailable, the assistant executes a **deterministic, rule-based explainability synthesizer**:
- Assembles grounded markdown responses directly from the structured `InvestigationContextEngine` and `EvidenceQualityAssessor`.
- Guarantees **100% test pass rate**, deterministic reproducibility, and zero external network leakage.

---

## 5. API Specification

- **Endpoint**: `POST /api/v1/intelligence/assistant/query`
- **Request Body**:
  ```json
  {
    "finding_id": "finding-uuid",
    "query": "Why was this classified as a regression?",
    "project_id": "proj-uuid"
  }
  ```
- **Response Schema**:
  ```json
  {
    "finding_id": "finding-uuid",
    "query": "Why was this classified as a regression?",
    "answer": "### Triage & Classification Explanation...\n\nFinding **f-123** is classified as **`REGRESSION`**...",
    "citations": [
      { "type": "finding", "id": "finding-uuid", "ref": "Finding finding-uuid" },
      { "type": "evidence", "id": "ev-456", "ref": "Evidence ev-456 (http_probe)" }
    ],
    "missing_evidence": ["Source code localization (file, handler, or AST line number)"],
    "confidence": "HIGH",
    "injection_detected": false
  }
  ```
