"""Database initialization and schema for real Django integration application."""
from __future__ import annotations

import os
import sqlite3
from typing import Any, Dict, List, Optional

DJANGO_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS django_tenants (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS django_articles (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    canary_token TEXT NOT NULL,
    tenant_id TEXT NOT NULL,
    author TEXT NOT NULL,
    FOREIGN KEY(tenant_id) REFERENCES django_tenants(id)
);

CREATE TABLE IF NOT EXISTS django_audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    actor TEXT NOT NULL,
    target_id TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
"""


def init_django_db(db_path: str) -> None:
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except Exception:
            pass

    conn = sqlite3.connect(db_path)
    with conn:
        conn.executescript(DJANGO_SCHEMA_SQL)
        conn.execute("INSERT INTO django_tenants (id, name) VALUES ('tenant-a', 'Acme Corp');")
        conn.execute("INSERT INTO django_tenants (id, name) VALUES ('tenant-b', 'Beta Industries');")

        # Seed canary articles
        conn.execute(
            "INSERT INTO django_articles (id, title, content, canary_token, tenant_id, author) "
            "VALUES ('art-a1', 'Acme Secret Strategy', 'Alpha strategic acquisition target.', 'CANARY_DJANGO_ALPHA_7721', 'tenant-a', 'alice');"
        )
        conn.execute(
            "INSERT INTO django_articles (id, title, content, canary_token, tenant_id, author) "
            "VALUES ('art-b1', 'Beta Internal Audit', 'Beta sensitive internal compliance review.', 'CANARY_DJANGO_BETA_9934', 'tenant-b', 'bob');"
        )
    conn.close()


def get_django_conn(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

