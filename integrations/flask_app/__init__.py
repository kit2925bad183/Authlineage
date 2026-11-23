"""Real Flask application integration module."""
from integrations.flask_app.app_fixed import create_fixed_app
from integrations.flask_app.app_vulnerable import create_vulnerable_app
from integrations.flask_app.database import get_connection, init_db

__all__ = [
    "create_vulnerable_app",
    "create_fixed_app",
    "init_db",
    "get_connection",
]

