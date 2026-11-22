"""Launcher script for AuthLineage.

Starts the Flask backend server serving both REST API (/api/*) and the built React frontend on http://127.0.0.1:5000.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from authlineage.api.app import create_app

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    host = "127.0.0.1"
    print("=" * 70)
    print("  AUTHLINEAGE — Authorization Regression Intelligence Platform")
    print(f"  Localhost URL: http://{host}:{port}")
    print(f"  API Endpoint:  http://{host}:{port}/api/health")
    print("  Security Mode: Enforced In-Process / Sandbox (No External Egress)")
    print("=" * 70)
    app = create_app()
    app.run(host=host, port=port, debug=False)

