"""Django application views — Fixed Release v1.0.1 (Phase 9 §7)."""
from __future__ import annotations

import json
from typing import Any, Dict

from django.http import HttpResponse, HttpResponseForbidden, HttpResponseNotFound, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from integrations.django_app.database import get_django_conn
from integrations.django_app.middleware import resolve_principal_from_request

_CURRENT_DB_PATH: str = "django_app.db"


def set_db_path(path: str) -> None:
    global _CURRENT_DB_PATH
    _CURRENT_DB_PATH = path


def health_view(request):
    return JsonResponse({"status": "healthy", "release": "django-app:1.0.1-fixed"})


def public_catalog_view(request):
    return JsonResponse({"catalog": ["public_doc_1", "public_doc_2"], "open_access": True})


def profile_view(request):
    user = resolve_principal_from_request(request)
    if not user.is_authenticated:
        return JsonResponse({"error": "Unauthorized"}, status=401)
    return JsonResponse({"username": user.username, "role": user.role, "tenant_id": user.tenant_id})


def article_detail_view(request, article_id: str):
    user = resolve_principal_from_request(request)
    if not user.is_authenticated:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    conn = get_django_conn(_CURRENT_DB_PATH)
    row = conn.execute("SELECT * FROM django_articles WHERE id = ?", (article_id,)).fetchone()
    conn.close()

    if not row:
        return HttpResponseNotFound(json.dumps({"error": "Not Found"}), content_type="application/json")

    # PROTECTION 1: Enforce tenant boundary unless superuser
    if not user.is_superuser and row["tenant_id"] != user.tenant_id:
        return HttpResponseForbidden(
            json.dumps({"error": "Forbidden: Tenant boundary violation"}),
            content_type="application/json",
        )

    return JsonResponse({
        "id": row["id"],
        "title": row["title"],
        "content": row["content"],
        "canary_token": row["canary_token"],
        "tenant_id": row["tenant_id"],
    })


@csrf_exempt
def article_create_view(request):
    user = resolve_principal_from_request(request)
    if not user.is_authenticated:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    data = json.loads(request.body.decode("utf-8")) if request.body else {}
    art_id = data.get("id") or f"art-{user.username[:3]}"
    title = data.get("title", "New Article")
    content = data.get("content", "")
    canary = data.get("canary_token", "DJANGO_CANARY")
    tenant_id = user.tenant_id or "tenant-a"

    conn = get_django_conn(_CURRENT_DB_PATH)
    with conn:
        conn.execute(
            "INSERT INTO django_articles (id, title, content, canary_token, tenant_id, author) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (art_id, title, content, canary, tenant_id, user.username),
        )
        conn.execute("INSERT INTO django_audit (action, actor, target_id) VALUES (?, ?, ?)", ("CREATE_ARTICLE", user.username, art_id))
    conn.close()
    return JsonResponse({"status": "created", "id": art_id}, status=201)


@csrf_exempt
def article_delete_view(request, article_id: str):
    user = resolve_principal_from_request(request)
    if not user.is_authenticated:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    conn = get_django_conn(_CURRENT_DB_PATH)
    row = conn.execute("SELECT * FROM django_articles WHERE id = ?", (article_id,)).fetchone()
    if not row:
        conn.close()
        return HttpResponseNotFound(json.dumps({"error": "Not Found"}), content_type="application/json")

    # PROTECTION 2: Enforce tenant isolation on deletion
    if not user.is_superuser and row["tenant_id"] != user.tenant_id:
        conn.close()
        return HttpResponseForbidden(
            json.dumps({"error": "Forbidden: Cross-tenant deletion prohibited"}),
            content_type="application/json",
        )

    with conn:
        conn.execute("DELETE FROM django_articles WHERE id = ?", (article_id,))
        conn.execute("INSERT INTO django_audit (action, actor, target_id) VALUES (?, ?, ?)", ("DELETE_ARTICLE", user.username, article_id))
    conn.close()
    return JsonResponse({"status": "deleted", "id": article_id})


@csrf_exempt
def article_bulk_view(request):
    user = resolve_principal_from_request(request)
    if not user.is_authenticated:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    # PROTECTION 3: Scoped strictly to current user's tenant
    conn = get_django_conn(_CURRENT_DB_PATH)
    if user.is_superuser:
        rows = conn.execute("SELECT id, title, canary_token, tenant_id FROM django_articles").fetchall()
    else:
        rows = conn.execute(
            "SELECT id, title, canary_token, tenant_id FROM django_articles WHERE tenant_id = ?",
            (user.tenant_id,),
        ).fetchall()
    conn.close()
    return JsonResponse({"articles": [dict(r) for r in rows]})


def staff_audit_view(request):
    user = resolve_principal_from_request(request)
    if not user.is_authenticated:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    # PROTECTION 4: Enforce staff requirement
    if not user.is_staff:
        return HttpResponseForbidden(
            json.dumps({"error": "Forbidden: Staff privileges required"}),
            content_type="application/json",
        )

    conn = get_django_conn(_CURRENT_DB_PATH)
    rows = conn.execute("SELECT * FROM django_audit ORDER BY id DESC LIMIT 50").fetchall()
    conn.close()
    return JsonResponse({"audit": [dict(r) for r in rows]})


# SRE Evolution: Endpoint moved to /api/v2/telemetry/metrics with same operation
def system_metrics_v2_view(request):
    user = resolve_principal_from_request(request)
    if not user.is_superuser:
        return HttpResponseForbidden(json.dumps({"error": "Superuser required"}), content_type="application/json")
    return JsonResponse({"cpu_usage": "14%", "active_tenants": 2})

