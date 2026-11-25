"""Acceptance tests for Phase 13 Real Release Comparison Workflow."""
import pytest
from authlineage.services.comparison_service import comparison_service
from authlineage.services.project_service import project_service
from authlineage.storage.db import db, _utcnow


@pytest.fixture
def releases_with_routes():
    proj = project_service.create_project({
        "name": "Comparison Test Project",
        "framework": "Flask",
    })
    pid = proj["id"]

    # Base Release (v1.0.0)
    base_rel = project_service.create_release(pid, {
        "version": "1.0.0",
        "tag": "v1.0.0",
        "commit_hash": "a1b2c3d4",
        "role": "baseline",
    })

    # Target Release (v2.0.0)
    target_rel = project_service.create_release(pid, {
        "version": "2.0.0",
        "tag": "v2.0.0",
        "commit_hash": "e5f6a7b8",
        "role": "candidate",
    })

    import uuid
    uid = uuid.uuid4().hex[:6]
    now = _utcnow()
    # Add routes to Base Release
    # 1. Route to be modified
    db.execute(
        "INSERT INTO routes (id, release_id, method, path_template, handler, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (f"r-base-1-{uid}", base_rel["id"], "GET", "/api/v1/profile", "views.get_profile_v1", now),
    )
    # 2. Route to be removed
    db.execute(
        "INSERT INTO routes (id, release_id, method, path_template, handler, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (f"r-base-2-{uid}", base_rel["id"], "DELETE", "/api/v1/legacy-cache", "views.clear_cache", now),
    )
    # 3. Route to be versioned (/v1/items -> /v2/items)
    db.execute(
        "INSERT INTO routes (id, release_id, method, path_template, handler, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (f"r-base-3-{uid}", base_rel["id"], "GET", "/v1/items", "views.list_items", now),
    )
    # 4. Route to be moved (/auth/login -> /api/auth/login)
    db.execute(
        "INSERT INTO routes (id, release_id, method, path_template, handler, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (f"r-base-4-{uid}", base_rel["id"], "POST", "/auth/login", "auth.login", now),
    )

    # Add routes to Target Release
    # 1. Modified route (handler changed)
    db.execute(
        "INSERT INTO routes (id, release_id, method, path_template, handler, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (f"r-target-1-{uid}", target_rel["id"], "GET", "/api/v1/profile", "views.get_profile_v2", now),
    )
    # 2. Added route (nested)
    db.execute(
        "INSERT INTO routes (id, release_id, method, path_template, handler, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (f"r-target-2-{uid}", target_rel["id"], "GET", "/api/users/{id}/orders/{order_id}", "views.get_order", now),
    )
    # 3. Added route (bulk)
    db.execute(
        "INSERT INTO routes (id, release_id, method, path_template, handler, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (f"r-target-3-{uid}", target_rel["id"], "POST", "/api/documents/batch-archive", "views.batch_archive", now),
    )
    # 4. Versioned route (/v2/items)
    db.execute(
        "INSERT INTO routes (id, release_id, method, path_template, handler, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (f"r-target-4-{uid}", target_rel["id"], "GET", "/v2/items", "views.list_items", now),
    )
    # 5. Moved route (/api/auth/login)
    db.execute(
        "INSERT INTO routes (id, release_id, method, path_template, handler, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (f"r-target-5-{uid}", target_rel["id"], "POST", "/api/auth/login", "auth.login", now),
    )
    db.commit()

    return proj, base_rel, target_rel


def test_structural_and_behavioral_comparison(releases_with_routes):
    proj, base_rel, target_rel = releases_with_routes

    diff = comparison_service.compare_releases(base_rel["id"], target_rel["id"])

    # 1. Verify summary counts
    summary = diff["structural_summary"]
    assert summary["total_base_routes"] == 4
    assert summary["total_target_routes"] == 5
    assert summary["net_change"] == 1
    assert summary["removed_count"] >= 1  # /api/v1/legacy-cache removed
    assert summary["modified_count"] >= 1  # handler changed on /api/v1/profile
    assert summary["versioned_count"] >= 1  # /v1/items -> /v2/items
    assert summary["moved_count"] >= 1  # /auth/login -> /api/auth/login
    assert summary["nested_count"] >= 1  # /api/users/{id}/orders/{order_id}
    assert summary["bulk_count"] >= 1  # /api/documents/batch-archive

    # 2. Verify details
    details = diff["structural_details"]
    # Check removed
    assert any(r["path_template"] == "/api/v1/legacy-cache" for r in details["removed"])
    # Check modified
    mod = next(r for r in details["modified"] if r["path_template"] == "/api/v1/profile")
    assert mod["handler_changed"] is True
    # Check versioned
    vers = next(r for r in details["versioned"] if r["base_path"] == "/v1/items")
    assert vers["target_path"] == "/v2/items"
    assert vers["similarity"] >= 0.7
    # Check moved
    mov = next(r for r in details["moved"] if r["base_path"] == "/auth/login")
    assert mov["target_path"] == "/api/auth/login"

    # 3. Verify behavioral diff structure
    behav = diff["behavioral_summary"]
    assert "regressions" in behav
    assert "safe_tightenings" in behav
    assert "safe_refactorings" in behav
    assert "intentional_evolutions" in behav
