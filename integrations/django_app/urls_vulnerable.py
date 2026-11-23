"""Django URL configuration — Vulnerable Release v1.0.0 (Phase 9 §7)."""
from django.urls import path

from integrations.django_app.views_vulnerable import (
    article_bulk_view,
    article_create_view,
    article_delete_view,
    article_detail_view,
    health_view,
    public_catalog_view,
    profile_view,
    staff_audit_view,
    system_metrics_v1_view,
)

urlpatterns = [
    path("health/", health_view, name="health"),
    path("api/v1/public/catalog/", public_catalog_view, name="public-catalog"),
    path("api/v1/profile/", profile_view, name="profile"),
    path("api/v1/articles/<str:article_id>/", article_detail_view, name="article-detail"),
    path("api/v1/articles/", article_create_view, name="article-create"),
    path("api/v1/articles/<str:article_id>/delete/", article_delete_view, name="article-delete"),
    path("api/v1/articles/bulk/export/", article_bulk_view, name="article-bulk"),
    path("api/v1/staff/audit/", staff_audit_view, name="staff-audit"),
    path("api/v1/system/metrics/", system_metrics_v1_view, name="system-metrics-v1"),
]

