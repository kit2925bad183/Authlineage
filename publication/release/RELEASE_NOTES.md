# AUTHLINEAGE v1.0.0 — RELEASE NOTES
## First Official Research Release of the AuthLineage Platform

**Release Version**: v1.0.0  
**Release Date**: 2026-11-23  
**Status**: General Research Availability  

---

### Highlights & Key Features

1. **Semantic Route Equivalence (SRE)**:
   - Dynamic equivalence matching between software releases across path renames, resource moves, version bumps, and bulk operations.
   - Combines hard structural parameter/method constraints with dynamic legitimate-principal probes.
2. **Effect-Based Authorization Oracle**:
   - High-fidelity oracle evaluating physical application side effects rather than superficial HTTP status codes.
   - Inspects physical SQLite table mutations, row differentials, and cryptographic canary token disclosures.
3. **Database Snapshot and Restoration Manager**:
   - Zero-pollution state preservation using SQLite Online Backup API and `PRAGMA wal_checkpoint(TRUNCATE)`.
   - Byte-identical SHA-256 state verification with fail-closed safety latching.
4. **Deterministic Policy Evolution Triage**:
   - 18 ordered deterministic priority rules distinguishing accidental access control regressions from intentional policy changes.
   - Eliminates false positives on intended relaxations backed by executable tests and documentation.
5. **Regression Localization Engine**:
   - Automated Git bisection isolating regression-introducing commits across commit histories while skipping unbuildable revisions.
6. **Content-Addressed Evidence Store**:
   - Immutably indexes probe requests, responses, database diffs, and triage decisions via SHA-256 keys with automatic credential redaction.
7. **Multi-Framework Integration**:
   - Live socket-level HTTP and WSGI support for Flask and Django 5.1 applications, alongside authentic permission model evaluations for MLflow and Wagtail.
8. **REST API & React Interactive Dashboard**:
   - FastAPI backend and React/TypeScript frontend providing interactive matrix exploration, observations, and evidence inspection.

