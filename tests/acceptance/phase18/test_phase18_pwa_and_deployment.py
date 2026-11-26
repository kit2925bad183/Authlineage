"""
Phase 18 Acceptance Tests: PWA Infrastructure & Deployment Readiness.
Verifies Web App Manifest, Service Worker implementation, offline fallback, Vercel configuration, and DEPLOYMENT.md.
"""

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
FRONTEND_DIR = REPO_ROOT / "frontend"


def test_manifest_webmanifest_valid():
    """Verify manifest.webmanifest exists, parses as valid JSON, and contains required PWA fields."""
    manifest_path = FRONTEND_DIR / "public" / "manifest.webmanifest"
    assert manifest_path.exists(), "frontend/public/manifest.webmanifest must exist"

    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest_data.get("name") == "AuthLineage — Authorization Regression Intelligence"
    assert manifest_data.get("short_name") == "AuthLineage"
    assert manifest_data.get("display") == "standalone"
    assert manifest_data.get("start_url") == "/"
    assert manifest_data.get("theme_color") == "#0F172A"

    icons = manifest_data.get("icons", [])
    assert len(icons) >= 2, "Must specify at least 192x192 and 512x512 icons"
    sizes = {icon["sizes"] for icon in icons}
    assert "192x192" in sizes
    assert "512x512" in sizes


def test_service_worker_asset_and_api_exclusion():
    """Verify sw.js exists, provides cache handlers, and excludes /api/ requests."""
    sw_path = FRONTEND_DIR / "public" / "sw.js"
    assert sw_path.exists(), "frontend/public/sw.js must exist"

    sw_code = sw_path.read_text(encoding="utf-8")
    assert "CACHE_NAME" in sw_code
    assert "addEventListener('install'" in sw_code or 'addEventListener("install"' in sw_code
    assert "addEventListener('fetch'" in sw_code or 'addEventListener("fetch"' in sw_code
    # Ensure /api/ calls bypass service worker cache
    assert "/api/" in sw_code
    assert "offline.html" in sw_code


def test_offline_html_fallback():
    """Verify offline.html fallback file exists and has styled recovery message."""
    offline_path = FRONTEND_DIR / "public" / "offline.html"
    assert offline_path.exists(), "frontend/public/offline.html must exist"

    content = offline_path.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in content
    assert "AuthLineage" in content
    assert "Offline" in content or "offline" in content


def test_brand_svg_assets():
    """Verify all required SVG brand assets exist and are valid XML."""
    required_svgs = [
        "logo-symbol.svg",
        "logo.svg",
        "logo-dark.svg",
        "favicon.svg",
        "pwa-192x192.svg",
        "pwa-512x512.svg",
    ]
    for filename in required_svgs:
        svg_path = FRONTEND_DIR / "public" / filename
        assert svg_path.exists(), f"frontend/public/{filename} must exist"
        content = svg_path.read_text(encoding="utf-8")
        assert "<svg" in content and "</svg>" in content


def test_vercel_json_configuration():
    """Verify root and frontend vercel.json configurations exist and have valid routing."""
    root_vercel = REPO_ROOT / "vercel.json"
    assert root_vercel.exists(), "Root vercel.json must exist"

    root_config = json.loads(root_vercel.read_text(encoding="utf-8"))
    assert "rewrites" in root_config
    assert root_config.get("outputDirectory") == "frontend/dist"

    frontend_vercel = FRONTEND_DIR / "vercel.json"
    assert frontend_vercel.exists(), "frontend/vercel.json must exist"


def test_deployment_documentation_complete():
    """Verify DEPLOYMENT.md contains instructions for Vercel, Docker, and environment variables."""
    deployment_doc = REPO_ROOT / "DEPLOYMENT.md"
    assert deployment_doc.exists(), "DEPLOYMENT.md must exist at root"

    content = deployment_doc.read_text(encoding="utf-8")
    assert "Vercel" in content
    assert "VITE_API_URL" in content
    assert "AUTHLINEAGE_SECRET_KEY" in content
    assert "admin@authlineage.org" in content
    assert "user@authlineage.org" in content
