"""Comprehensive Flask fixture application with a KNOWN route list for adapter verification.

Used for testing 100% route recall, parameter normalization, HTTP method extraction,
and authentication handling.
"""
from __future__ import annotations

from flask import Blueprint, Flask, jsonify, request

app = Flask(__name__)

# Blueprint for nested routing
v1_bp = Blueprint("v1", __name__, url_prefix="/api/v1")


@v1_bp.route("/users/<int:user_id>/profile", methods=["GET", "PUT"])
def user_profile(user_id: int):
    return jsonify({"user_id": user_id})


@v1_bp.route("/organizations/<string:org_slug>/members", methods=["GET"])
def org_members(org_slug: str):
    return jsonify({"org": org_slug, "members": []})


app.register_blueprint(v1_bp)


@app.route("/", methods=["GET"])
def index():
    return jsonify({"service": "fixture-flask-app", "status": "online"})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"})


@app.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({"status": "ok"})


@app.route("/api/docs", methods=["GET", "POST"])
def docs():
    if request.method == "POST":
        return jsonify({"created": True}), 201
    return jsonify({"docs": []})


@app.route("/api/docs/<int:doc_id>", methods=["GET", "PUT", "DELETE"])
def doc_detail(doc_id: int):
    return jsonify({"id": doc_id})


@app.route("/api/docs/<string:category>/list", methods=["GET"])
def doc_category_list(category: str):
    return jsonify({"category": category, "items": []})


@app.route("/api/files/<path:filepath>", methods=["GET"])
def file_download(filepath: str):
    return jsonify({"path": filepath})


@app.route("/api/secure/admin", methods=["GET"])
def secure_admin():
    auth = request.authorization
    if not auth or auth.username != "admin" or auth.password != "secret":
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({"admin": True})


# Explicit canonical expected route catalog for 100% recall verification:
# Each item is (HTTP_METHOD, NORMALIZED_PATH_TEMPLATE)
EXPECTED_ROUTES = {
    ("GET", "/"),
    ("GET", "/health"),
    ("GET", "/api/health"),
    ("GET", "/api/docs"),
    ("POST", "/api/docs"),
    ("GET", "/api/docs/{doc_id}"),
    ("PUT", "/api/docs/{doc_id}"),
    ("DELETE", "/api/docs/{doc_id}"),
    ("GET", "/api/docs/{category}/list"),
    ("GET", "/api/files/{filepath}"),
    ("GET", "/api/secure/admin"),
    ("GET", "/api/v1/users/{user_id}/profile"),
    ("PUT", "/api/v1/users/{user_id}/profile"),
    ("GET", "/api/v1/organizations/{org_slug}/members"),
}

