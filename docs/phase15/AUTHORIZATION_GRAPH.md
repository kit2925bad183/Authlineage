# Authorization Relationship Graph Engine

## 1. Overview & Architectural Role
The **Authorization Relationship Graph** (`authlineage/intelligence/graph.py`) models, traverses, and visualizes the complex network of entities governing application authorization. It bridges high-level architectural assets (projects, releases, commits) with granular operational elements (endpoints, resources, principals, policies, findings, and evidence items).

A central contribution of the graph engine is its explicit mathematical separation between **verified edges** (substantiated by foreign keys, dynamic probe traces, or content-addressed evidence hashes) and **inferred edges** (heuristically extracted resource entities or semantic path equivalence).

---

## 2. Graph Data Model

### 2.1 Node Types (`NodeType`)
| Type | Identifier Format | Description |
| :--- | :--- | :--- |
| `project` | `proj:{uuid}` | Target application workspace or repository. |
| `release` | `rel:{uuid}` | Software version tag or deployment build. |
| `commit` | `commit:{hash}` | Underlying Git commit SHA or revision. |
| `route` | `route:{uuid}` | Mapped HTTP endpoint with method, path, and handler. |
| `resource` | `resource:{token}` | Entity namespace (e.g. `billing`, `tenant`, `users`). |
| `principal` | `principal:{id}` | Authenticated actor profile (role, tenant, permissions). |
| `policy` | `policy:{id}` | Declared guard, decorator, or middleware rule. |
| `finding` | `finding:{uuid}` | Detected broken-access-control flaw or regression. |
| `evidence` | `evidence:{id}` | Concrete probe trace, differential diff, or DB mutation. |

### 2.2 Edge Classification (`EdgeType`)
1. **Verified (`verified`)**:
   - `project` $\xrightarrow{\text{has\_release}}$ `release` (foreign key)
   - `release` $\xrightarrow{\text{declares\_route}}$ `route` (framework route table)
   - `release` $\xrightarrow{\text{built\_from\_commit}}$ `commit` (commit metadata)
   - `finding` $\xrightarrow{\text{affects\_route}}$ `route` (explicit route binding)
   - `finding` $\xrightarrow{\text{supported\_by\_evidence}}$ `evidence` (evidence foreign key)
   - `evidence` $\xrightarrow{\text{executed\_by\_principal}}$ `principal` (caller binding)
   - `finding` $\xrightarrow{\text{linked\_to}}$ `finding` (human analyst or verified causal link)
2. **Inferred (`inferred`)**:
   - `route` $\xrightarrow{\text{operates\_on\_resource}}$ `resource` (lexical token extraction)
   - `project` $\xrightarrow{\text{manages\_resource}}$ `resource` (inferred domain namespace)
   - `finding` $\xrightarrow{\text{affects\_route}}$ `route` (template pattern match)

---

## 3. Traversal & Graph Operations

### 3.1 Depth-Bounded Neighborhood Traversal (Subgraph)
Given a center node (e.g. `finding:abc-123`), the engine executes breadth-first traversal bounded by parameter `max_depth` (default: 2, range: 1–4):
```python
queue = deque([(center_node_id, 0)])
while queue:
    curr, depth = queue.popleft()
    if depth >= max_depth:
        continue
    for neighbor in adjacency[curr]:
        ...
```
This isolates the localized causal chain (e.g. Finding $\to$ Evidence $\to$ Principal, and Finding $\to$ Route $\to$ Resource) without loading irrelevant parts of large enterprise codebases.

### 3.2 Graph Metrics
For any queried project or subgraph, the engine deterministically computes:
- Node count ($V$)
- Edge count ($E$)
- Graph Density:
  $$D = \frac{2E}{V(V - 1)} \quad (V > 1)$$
- Count of verified vs. inferred relationships.

---

## 4. API Endpoints

- **Full Project Graph**: `GET /api/v1/intelligence/graph?project_id={id}&node_types={types}&max_depth={d}`
- **Centered Subgraph**: `GET /api/v1/intelligence/subgraph?project_id={id}&center_node_id={node_id}&max_depth={d}`
- **Finding Links**: `GET /api/v1/intelligence/links?finding_id={id}`
- **Create Finding Link**: `POST /api/v1/intelligence/links`
  ```json
  {
    "project_id": "proj-uuid",
    "source_finding_id": "f1-uuid",
    "target_finding_id": "f2-uuid",
    "link_type": "SHARES_HANDLER",
    "notes": "Both endpoints handled by AccountsController",
    "verified": true
  }
  ```

---

## 5. UI Integration
Visualized in `frontend/src/pages/AuthorizationGraphPage.tsx`:
- Interactive matrix grouping nodes by logical type.
- Distinct color-coded badges: Projects (blue), Releases (purple), Routes (cyan), Resources (emerald), Findings (rose), Evidence (amber).
- Verified edges rendered as solid emerald indicators; inferred edges rendered as dashed amber indicators.
- Instant drill-down opening findings directly in the **Security Investigation Workspace**.
