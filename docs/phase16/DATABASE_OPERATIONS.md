# AUTHLINEAGE — DATABASE OPERATIONS & DUAL-ENGINE ARCHITECTURE
## Schema Integrity, Migration Strategy, PostgreSQL/SQLite Operations & Concurrency
**Status:** PRODUCTION SPECIFICATION  
**Version:** 1.0.0-ENTERPRISE  
**Scope:** Relational Persistence, Migrations, Indexing & Concurrency Controls  

---

## 1. DUAL-ENGINE DATABASE ARCHITECTURE

AuthLineage provides transparent support for two database backends:

1. **PostgreSQL 16 (Enterprise Production):**
   - Configured via `AUTHLINEAGE_DATABASE_URL=postgresql://user:pass@host:5432/dbname`.
   - Utilizes `psycopg2` driver.
   - Supports high concurrent write workloads, streaming replication, and connection pooling.
2. **SQLite 3 (Local Development & Deterministic Research Testing):**
   - Configured via `AUTHLINEAGE_DATABASE_URL=sqlite:///path/to/authlineage.db` or default file path.
   - Enforces `PRAGMA foreign_keys = ON;`.
   - Runs in `PRAGMA journal_mode = WAL;` (Write-Ahead Logging) to allow concurrent non-blocking readers alongside active writers.
   - Thread-safe connection management via thread-local connection pooling (`threading.local`).

---

## 2. SCHEMA MIGRATION STRATEGY

Database schema evolution is managed via sequential, non-destructive forward migrations tracked in the `schema_migrations` table:

| Version | Name | Applied At | Key Table / Column Modifications |
| :---: | :--- | :--- | :--- |
| **1** | `initial_schema` | Phase 1 | `projects`, `releases`, `routes`, `analyses`, `findings`, `audit_logs` |
| **2** | `phase7_benchmarks_and_localization` | Phase 7 | `localization_runs`, `release_observations`, `benchmark_datasets`, `benchmark_cases`, `benchmark_runs` |
| **3** | `phase12_production_readiness` | Phase 12 | `workspaces`, `workspace_members`, `api_keys`, `jobs`, `notifications`, `finding_comments` |
| **4** | `phase13_workflows_and_continuous_monitoring` | Phase 13 | `principals`, `scenarios`, `monitors`, `timeline_events`, project environment and release parentage |
| **5** | `phase15_advanced_security_intelligence` | Phase 15 | `investigation_notes`, `evidence_reviews`, `finding_links` |
| **6** | `phase16_enterprise_production` | Phase 16 | `users`, `user_sessions`, expanded `jobs` (retries, timeouts, heartbeat), expanded `audit_logs` (workspace, outcome, IP) |

All migrations are idempotent (`IF NOT EXISTS` / `ALTER TABLE ... ADD COLUMN` try-catch blocks) and execute automatically upon application startup without data destruction.

---

## 3. INDEX COVERAGE & QUERY PERFORMANCE

To maintain sub-10ms query latencies under enterprise data volumes:
- Foreign key lookup indexes: `idx_releases_project`, `idx_routes_release`, `idx_analyses_project`, `idx_findings_analysis`.
- Tenant scoping indexes: `idx_workspace_members_ws`, `idx_jobs_workspace`, `idx_user_sessions_ws`, `idx_audit_logs_ws`.
- Security token lookup indexes: `idx_users_email`, `idx_user_sessions_token`, `idx_api_keys_hash`.
- Finding and triage indexes: `idx_findings_project`, `idx_triage_runs_fingerprint`, `idx_triage_evidence_hash`.
- Timeline and event indexes: `idx_timeline_created`, `idx_audit_logs_timestamp`.
