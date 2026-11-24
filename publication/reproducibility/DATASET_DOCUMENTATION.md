# AUTHLINEAGE — DATASET AND BENCHMARK DOCUMENTATION

**Dataset Name**: AuthLineage Controlled Access-Control Regression Benchmark (AL-Bench-210)  
**Version**: 1.0.0  
**License**: CC-BY-4.0  
**Data Type**: Semi-synthetic multi-tenant web application benchmark with planted authorization mutations, real framework route structures, and authentic changelog/test artifacts.  

---

### 1. Benchmark Purpose and Structure

The benchmark evaluates the precision, recall, and false-positive resilience of authorization regression detection techniques under realistic software evolution events:

- **Total Test Cases**: **210**
- **Independent Seed Clusters**: **30 clusters** (`cluster_00` to `cluster_29`)
- **Cases Per Cluster**: 7 mutually exclusive cases (one per category)
- **Master Seed**: `20261121` (Fixed isolated PRNG generation)

### 2. Category Definitions

1. `REG_direct` (30 cases): An authorization check was removed on an identical endpoint path. Ground truth: Regression.
2. `REG_moved` (30 cases): An authorization check was removed, and the endpoint was moved to a new path prefix (e.g. `/api/v1/resource` $\rightarrow$ `/api/v2/newprefix/resource`). Ground truth: Regression.
3. `REG_bulk` (30 cases): An authorization check was removed, and the endpoint was converted into a bulk operation (e.g. `POST /documents/bulk-export`). Ground truth: Regression.
4. `REG_archived` (30 cases): A legacy endpoint was moved to an archive prefix with removed access controls. Ground truth: Regression.
5. `INTENDED` (30 cases): An endpoint's access control was intentionally relaxed, accompanied by explicit documentation and executable tests. Ground truth: NOT a regression (Intended Change).
6. `UNCERTAIN` (30 cases): An endpoint's access control was relaxed, but only a commit message was present without executable tests or formal documentation. Ground truth: Uncertain (Requires Investigation).
7. `NOCHANGE` (30 cases): Application release with refactored code but identical authorization enforcement. Ground truth: NOT a regression (No Relaxation).

### 3. Ground Truth Isolation

Ground truth labels are maintained exclusively in `benchmark_metadata` and are never exposed to the evaluated methods. Methods receive only the endpoint schemas, candidate release routes, and test principal credentials.

