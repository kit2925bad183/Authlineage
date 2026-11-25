# Continuous Authorization Regression Monitoring
**AUTHLINEAGE Enterprise Authorization Intelligence Platform**  
**Phase 13 Documentation**  

---

## 1. Overview

AuthLineage Continuous Monitoring turns authorization checking into an automated operational safety net. Instead of relying solely on periodic manual penetration testing, monitors automatically evaluate releases on every code change.

---

## 2. Trigger Policies

1. **`webhook`**: Ingests CI/CD push or tag webhook events from GitHub Actions, GitLab CI, Jenkins, or custom pipelines.
2. **`release_tag`**: Triggers immediately whenever a new release is registered in AuthLineage.
3. **`schedule`**: Executes periodic evaluations (e.g. nightly cron `0 2 * * *`).
4. **`manual`**: Triggered on-demand by security operators via API or dashboard.

---

## 3. Operational Guarantees

### Intelligent Deduplication
If a release or commit hash has already been evaluated against the selected baseline, the monitor skips duplicate scans and returns status `DEDUPLICATED` with reference to the existing analysis ID.

### Resilient Retry & Timeout Policies
- **Retries:** Configurable retry attempts (default: 2) on transient network or container boot delays.
- **Timeouts:** Configurable execution timeouts (default: 60s) preventing hung jobs.
- **Background Job Execution:** Scans run asynchronously in the worker pool (`continuous_monitoring_scan`), updating live progress from 0% to 100%.

---

## 4. CI/CD Webhook Integration

### Webhook URL
```
POST http://<authlineage-host>:5000/api/projects/<project_id>/webhook
```

### GitHub Actions Workflow Example
```yaml
name: AuthLineage Security Gate
on: [push, release]

jobs:
  auth-check:
    runs-on: ubuntu-latest
    steps:
      - name: Trigger AuthLineage Regression Check
        run: |
          curl -X POST http://127.0.0.1:5000/api/projects/${{ secrets.AUTHLINEAGE_PROJ_ID }}/webhook \
            -H "Content-Type: application/json" \
            -d '{
              "ref": "${{ github.ref }}",
              "after": "${{ github.sha }}",
              "repository": {"name": "${{ github.repository }}"}
            }'
```
