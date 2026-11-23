# Phase 7: Content-Addressed Evidence Storage (CAS)

## 1. Overview and Core Philosophy

In security research and regression intelligence, forensic evidence must be **immutable**, **tamper-evident**, and **reproducible**. Mutable database IDs or timestamp-dependent filenames lead to provenance drift and irreproducible findings.

AuthLineage implements a **Content-Addressed Store (CAS)** where:
1. Every record's primary identifier is its cryptographic content hash:
   \[
   \text{Address} = \text{SHA256}(\text{Canonicalize}(\text{Record}))
   \]
2. Storage paths are strictly derived from the hash using two-level prefix sharding:
   \[
   \text{Path} = \text{records}/\langle \text{type} \rangle/\langle h_{0:2} \rangle/\langle h_{2:4} \rangle/\langle h \rangle.\text{json}
   \]
3. Identical findings automatically deduplicate to the same hash.
4. Tampering with any byte on disk is immediately detected upon retrieval.

---

## 2. Canonicalization Engine (`authlineage.storage.canonicalize`)

Cryptographic hashing over JSON data across different environments (Python 3.14, Node.js, V8, SQLite) requires strict canonicalization:
1. **Recursive Key Sorting**: All JSON object keys are sorted lexicographically at every nesting depth.
2. **Transient Field Stripping**: Runtime-dependent transients (`created_at`, `timestamp`, `elapsed_seconds`, `content_hash`) are stripped before hashing.
3. **Floating Point Standardization**: Floating-point values are formatted deterministically (stripping trailing zeros after decimal, preventing `-0.0`).
4. **Secret Redaction**: Any key matching sensitive patterns (`authorization`, `api_key`, `token`, `secret`, `password`) is automatically redacted with `[REDACTED_SECRET]` before storage or hashing.
5. **UTF-8 Byte Encoding**: Enforced without whitespace variations (`separators=(',', ':')`).

---

## 3. Provenance DAG & Integrity

Every record in the Content-Addressed Store carries a provenance envelope:
- `record_type`: Type descriptor (`witness`, `oracle_observation`, `sre_mapping`, `triage_verdict`, `localization_result`).
- `parent_hashes`: A list of SHA-256 addresses of antecedent evidence.
- `schema_version`: Semantic schema version.
- `metadata`: Project, release, and tool identifiers.

The DAG structure guarantees that any modification to an underlying witness or oracle observation cascades a hash change up to the final triage verdict, creating a verifiable cryptographic audit trail.

---

## 4. Path Traversal & Security Boundaries

Path traversal attacks (e.g. `../../etc/passwd`) are thwarted at the root:
- Content hashes are validated against strict regex `^[a-f0-9]{64}$`.
- Record types are validated against `^[a-zA-Z0-9_-]+$`.
- Resolved file paths are asserted to be relative to the initialized storage root (`Path.resolve().is_relative_to(root)`). Attempted escapes raise `PathTraversalError`.

