# Natural Language Security Search & AST Query Translation

## 1. Overview & Security Boundary
Traditional security search interfaces either require complex database query syntax (SQL/GraphQL) or use naive full-text substring matching that fails to understand security semantics (e.g. distinguishing a "critical regression" from a "low severity read with high risk").

The **Natural Language Security Search Engine** (`authlineage/intelligence/search.py`) translates unstructured natural language inquiries into validated, strongly typed **Filter AST** (Abstract Syntax Tree) representations.

### CRITICAL INVARIANT: Zero SQL Injection Surface
> Natural language inputs are **NEVER** concatenated into raw SQL strings.
> The parser strictly translates words into a whitelist of validated enums, numbers, and tokens.
> Database execution exclusively utilizes parameterized queries (`?`) scoped strictly by workspace `project_id`.

---

## 2. Filter AST Specification

```python
@dataclass
class FilterAST:
    triage_status: Optional[List[str]] = None       # e.g. ["REGRESSION", "RELAXATION"]
    severity: Optional[List[str]] = None            # e.g. ["CRITICAL", "HIGH"]
    methods: Optional[List[str]] = None             # e.g. ["DELETE", "POST"]
    resource_keywords: Optional[List[str]] = None   # e.g. ["billing", "accounts"]
    min_risk_score: Optional[float] = None          # e.g. 70.0
    min_quality_score: Optional[float] = None       # e.g. 70.0 (audit ready)
    max_quality_score: Optional[float] = None       # e.g. 50.0 (incomplete evidence)
    has_effect_divergence: Optional[bool] = None    # e.g. True (state mutation)
```

---

## 3. Query Semantic Parsing Rules

The regex parser inspects the query with context awareness:
1. **Triage Classification**:
   - `"regression"` $\to$ `triage_status: ["REGRESSION"]`
   - `"relaxation"`, `"relaxed"` $\to$ `triage_status: ["RELAXATION"]`
   - `"uncertain"`, `"indeterminate"` $\to$ `triage_status: ["UNCERTAIN"]`
   - `"intended"`, `"safe"` $\to$ `triage_status: ["INTENDED"]`
2. **Risk Qualifiers**:
   - `"high risk"`, `"highest risk"` $\to$ `min_risk_score: 70.0`
   - `"critical risk"` $\to$ `min_risk_score: 85.0`
   - *Negative lookahead*: Prevents `"high"` in `"high risk"` from erroneously flagging `severity: ["HIGH"]`.
3. **Severity Modifiers**:
   - `"critical"` $\to$ `severity: ["CRITICAL"]`
   - `"high"` $\to$ `severity: ["HIGH"]`
   - `"medium"` $\to$ `severity: ["MEDIUM"]`
   - `"low"` $\to$ `severity: ["LOW"]`
4. **HTTP Operation Profiles**:
   - `"get"`, `"post"`, `"put"`, `"delete"`, `"patch"` $\to$ mapped to uppercase methods.
   - `"mutating"`, `"state-changing"` $\to$ `["POST", "PUT", "PATCH", "DELETE"]`.
5. **Resource Entities**:
   - Recognizes domain nouns: `billing`, `user`, `admin`, `tenant`, `org`, `account`, `payment`, `order`, `token`, `auth`, `data`, `profile`.
6. **Evidence Completeness**:
   - `"low quality"`, `"missing evidence"`, `"incomplete"` $\to$ `max_quality_score: 50.0`.
   - `"high quality"`, `"audit ready"` $\to$ `min_quality_score: 70.0`.

---

## 4. Query Execution & Results Enrichment

When a query is executed:
1. The validated `FilterAST` runs as a parameterized query filtering `project_id`, `severity`, and `triage_outcome`.
2. Matches are filtered in-memory for path keywords, methods, and effect divergence.
3. Every matching finding is enriched with live `risk_score`, `risk_level`, `evidence_quality_score`, and `quality_band`.
4. The response includes an explicit natural language explanation of the applied criteria.

---

## 5. API Specification

- **Endpoint**: `POST /api/v1/intelligence/search`
- **Request Body**:
  ```json
  {
    "project_id": "proj-uuid",
    "query": "critical regressions in billing with high risk",
    "limit": 50
  }
  ```
- **Response Schema**:
  ```json
  {
    "query": "critical regressions in billing with high risk",
    "parsed_ast": {
      "triage_status": ["REGRESSION"],
      "severity": ["CRITICAL"],
      "min_risk_score": 70.0,
      "resource_keywords": ["billing"],
      "methods": null
    },
    "explanation": "Searching for findings matching: Triage status in ['REGRESSION']; Risk score >= 70.0; Severity in ['CRITICAL']; Target path/resource matches: ['billing']",
    "total_matches": 1,
    "matches": [
      {
        "id": "finding-1",
        "title": "Billing Regression",
        "severity": "CRITICAL",
        "triage_outcome": "REGRESSION",
        "original_route": "POST /api/v1/billing/invoices",
        "risk_score": 88.5,
        "risk_level": "CRITICAL",
        "evidence_quality_score": 85.0,
        "quality_band": "HIGH"
      }
    ]
  }
  ```
