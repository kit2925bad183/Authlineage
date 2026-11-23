# Phase 8: Experimental Reproducibility & Determinism Report

## 1. Reproducibility Architecture

Experimental reproducibility in AuthLineage is achieved by eliminating all non-deterministic factors:

1. **Seed Isolation**:
   - Master seed: `20261121`.
   - Every category instance derives an isolated random number generator state:
     \[
     \text{seed}_{c, i} = \text{DeriveSeed}(20261121, c, i)
     \]
   - Cross-case RNG pollution is mathematically impossible.
2. **Exclusion of Transient Metadata**:
   - Non-deterministic runtime measurements (CPU clock ticks, timestamps, millisecond durations) are strictly excluded from `per_case.json`.
   - All runtime metrics are segregated into `summary.json` and `reproducibility_manifest.json`.
3. **Canonical Serialization**:
   - Deterministic key ordering (`sort_keys=True`).
   - Standardized UTF-8 encoding without OS-dependent CRLF translation (`newline="\n"`).
   - Numerical stabilization of floating-point values.

---

## 2. Verification Log

```bash
$ python scripts/verify_reproducibility.py --input-dir experiments/results/controlled
Capturing baseline hash for C:\AUTHLINEAGE.APP\experiments\results\controlled\per_case.json...
Baseline SHA-256: 02aa83a1b5aef1f6a8f0457ec56a930d5941399be5e27931a84597ae5e4e8407
Re-executing runner with instances=30, seed=20261121...
Re-execution SHA-256: 02aa83a1b5aef1f6a8f0457ec56a930d5941399be5e27931a84597ae5e4e8407

[SUCCESS] Deterministic reproducibility VERIFIED: 100% byte-identical per_case.json output.
```

---

## 3. Environment & Provenance Record

| Environment Parameter | Recorded Value |
| :--- | :--- |
| **Operating System** | Windows 11 / Windows Server x64 |
| **Python Version** | 3.14.6 |
| **NumPy Version** | 2.2.3 |
| **Pandas Version** | 2.2.3 |
| **Matplotlib Version** | 3.11.2 |
| **Master Seed** | `20261121` |
| **Total Test Cases** | 210 |
| **Total Clusters** | 30 |
| **per_case.json SHA-256** | `02aa83a1b5aef1f6a8f0457ec56a930d5941399be5e27931a84597ae5e4e8407` |
| **Git Commit Reference** | `c07926b` (Phase 7 baseline) |

