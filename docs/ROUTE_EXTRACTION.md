# AuthLineage: Route Normalization & Extraction Reference

**Package:** `authlineage.adapters.route_extractor`  
**Document ID:** `docs/ROUTE_EXTRACTION.md`  
**Status:** COMPLETE (Phase 3 Baseline)  

---

## 1. Route Normalization Philosophy

To compare endpoints across releases and frameworks, paths must be normalized to a unified canonical template format:
1. Dynamic segments use curly braces `{param}`.
2. HTTP methods are uppercase and explicit.
3. Automatically generated auxiliary methods (`HEAD`, `OPTIONS`) are dropped from the security inventory.
4. Redundant multiple slashes (`//api///docs`) are collapsed to single slashes (`/api/docs`).
5. Trailing slashes are stripped on normalized path templates to ensure cross-framework equivalence.

---

## 2. Supported Path Patterns & Converters

### 2.1 Flask / Werkzeug Converters
Converted by `normalize_werkzeug_rule_path(rule_str)`:

| Original Werkzeug Pattern | Normalized Template | Inferred Param Role |
|---|---|---|
| `/users/<int:user_id>` | `/users/{user_id}` | `ParamRole.OBJ_ID` |
| `/items/<item_id>` | `/items/{item_id}` | `ParamRole.OBJ_ID` |
| `/organizations/<string:org_slug>/members` | `/organizations/{org_slug}/members` | `ParamRole.UNKNOWN` |
| `/files/<path:filepath>` | `/files/{filepath}` | `ParamRole.UNKNOWN` |
| `/tenants/<int:tenant_id>/docs/<int:doc_id>` | `/tenants/{tenant_id}/docs/{doc_id}` | `tenant_id`: `TENANT_ID`, `doc_id`: `OBJ_ID` |

### 2.2 Django Path Converters & Regex
Converted by `normalize_django_pattern(raw_pattern)`:

| Original Django Pattern | Normalized Template | Inferred Param Role |
|---|---|---|
| `users/<int:pk>/` | `/users/{pk}` | `ParamRole.OBJ_ID` |
| `articles/<slug:slug>/` | `/articles/{slug}` | `ParamRole.UNKNOWN` |
| `files/<path:file_path>/` | `/files/{file_path}` | `ParamRole.UNKNOWN` |
| `^legacy/(?P<item_id>\d+)/export/$` | `/legacy/{item_id}/export` | `ParamRole.OBJ_ID` |
| `sitemap\.xml$` | `/sitemap.xml` | `None` |

---

## 3. Method Normalization & Filtering

### 3.1 Dropping `HEAD` and `OPTIONS`
In Werkzeug, every route decorated with `GET` automatically registers `HEAD` and `OPTIONS` unless explicitly disabled.
- **Why Drop?** Probing authorization regressions on `HEAD` and `OPTIONS` leads to severe false alarms (CORS preflight requests return 200/204 without enforcing resource-level access control).
- **Rule:** `routes_from_werkzeug_map` computes:
  $$\mathcal{M}_{extracted} = \mathcal{M}_{rule} \setminus \{\text{"HEAD"}, \text{"OPTIONS"}\}$$

### 3.2 Django `ANY` Semantics
Django URL patterns do not define HTTP verbs at the routing layer; instead, dispatching occurs inside the view (e.g. `if request.method == 'POST': ...` or `View.dispatch()`).
- Extracted routes record `method="ANY"`.
- During Phase 4 / Phase 5 SRE probing, method compatibility evaluates whether the target endpoint responds to candidate verbs.

---

## 4. Confidence Scores & Unsupported Edge Cases

Every extracted `Route` model includes an extraction confidence score between `0.0` and `1.0`:
- **Confidence 1.0 (Direct Introspection):** Produced when extracting directly from a live `url_map` or `urlpatterns` structure where all parameter names and handlers are definitively resolved.
- **Confidence 0.8 (Static AST Extraction):** Produced when parsing abstract syntax trees without runtime evaluation.
- **Confidence 0.5 (Uncertain / Complex Regex):** Reduced when a route utilizes complex regex patterns (unnamed capture groups, lookaheads).
- **Confidence 0.0 (Introspection Failure):** Returned when an error occurs during in-container script execution, explicitly logging the failure in `handler` rather than dropping the route silently.

### Unsupported Route Patterns
- **Regex Negative Lookaheads / Lookbehinds:** E.g., `^(?!admin/)` cannot be mapped cleanly to a single `{param}` template.
- **Dynamic Runtime URL Mutations:** Application code that dynamically modifies `urlpatterns` or `url_map` after application startup.

