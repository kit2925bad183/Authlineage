# AuthLineage State Restoration Specification

## 1. The Non-Contamination Imperative

In automated authorization regression testing, sequential probing introduces a critical vulnerability: **state contamination**.

Consider the following scenario:
1. Probe 1 tests an unauthorized `DELETE /api/v1/documents/100`. If the route is vulnerable, document `100` is deleted from the database.
2. Probe 2 subsequently tests an unauthorized `PUT /api/v1/documents/100`.
3. If state is not restored, Probe 2 receives a `404 Not Found` because document `100` was previously destroyed. The oracle might falsely classify this as an authorization denial or inconclusive test, masking a potential vulnerability.

**AuthLineage guarantees zero cross-probe contamination** via strict transaction-level state restoration.

---

## 2. The 5-Stage Non-Contamination Lifecycle

The execution lifecycle enforced in `authlineage.execution.executor.execute_with_lifecycle` executes five discrete steps:

```
[Target Application Store]
          │
          ▼
   1. SNAPSHOT ───────► (Initial Store Image in Memory)
          │
          ▼
    2. EXECUTE ───────► (HTTP Probe dispatched to target)
          │
          ▼
     3. DIFF   ───────► (Compute State Delta: Changed & Deleted Entities)
          │
          ▼
    4. RESTORE ───────► (Rollback to Initial Store Image inside `finally`)
          │
          ▼
    5. VERIFY  ───────► (Verify restoration success; raise StateRestorationError if failed)
```

### Guaranteed `finally` Execution
Step 4 and 5 are wrapped inside a Python `try ... finally` block:
```python
initial_snapshot = target.snapshot()
try:
    observation = target.send(...)
    if diff_fn and initial_snapshot is not None:
        post_snapshot = target.snapshot()
        state_diff = diff_fn(initial_snapshot, post_snapshot)
finally:
    if initial_snapshot is not None:
        restoration_res = target.restore(initial_snapshot)
        if not restoration_res.success:
            raise StateRestorationError(...)
```

Even if:
- The target application throws an unhandled exception (`500 Internal Server Error`).
- The execution client encounters a connection reset or timeout.
- An unexpected error occurs during diff parsing.

**State is guaranteed to be restored prior to the caller receiving control.**

---

## 3. Failure Handling & `StateRestorationError`

If a database connection is dropped, disk write fails, or an in-memory rollback cannot be confirmed:
1. `target.restore(snap)` returns `RestorationResult(success=False, error=...)`.
2. `execute_with_lifecycle` immediately raises `authlineage.execution.exceptions.StateRestorationError`.
3. Testing halts for that container/sandbox immediately, preventing subsequent probes from executing on corrupted state.

