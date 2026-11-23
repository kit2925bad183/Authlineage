"""SQLite database layer and seed utility for the real Flask integration application."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS tenants (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,           -- 'admin', 'user'
    tenant_id TEXT,
    FOREIGN KEY(tenant_id) REFERENCES tenants(id)
);

CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    canary_token TEXT NOT NULL,
    tenant_id TEXT NOT NULL,
    owner_id TEXT NOT NULL,
    FOREIGN KEY(tenant_id) REFERENCES tenants(id),
    FOREIGN KEY(owner_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event TEXT NOT NULL,
    user_id TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
"""


def init_db(db_path: str) -> None:
    """Initializes schema and seeds realistic multi-tenant fixture data."""
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except Exception:
            pass

    conn = sqlite3.connect(db_path)
    with conn:
        conn.executescript(SCHEMA_SQL)
        # Seed Tenants
        conn.execute("INSERT INTO tenants (id, name) VALUES ('tenant-a', 'Acme Corp');")
        conn.execute("INSERT INTO tenants (id, name) VALUES ('tenant-b', 'Beta Industries');")

        # Seed Users
        # Admin
        conn.execute(
            "INSERT INTO users (id, username, password_hash, role, tenant_id) "
            "VALUES ('u-admin', 'admin', 'hash_admin_secret', 'admin', 'tenant-a');"
        )
        # Tenant A Normal User
        conn.execute(
            "INSERT INTO users (id, username, password_hash, role, tenant_id) "
            "VALUES ('u-alice', 'alice', 'hash_alice_secret', 'user', 'tenant-a');"
        )
        # Tenant B Normal User
        conn.execute(
            "INSERT INTO users (id, username, password_hash, role, tenant_id) "
            "VALUES ('u-bob', 'bob', 'hash_bob_secret', 'user', 'tenant-b');"
        )
        # Regular Normal User without specific tenant
        conn.execute(
            "INSERT INTO users (id, username, password_hash, role, tenant_id) "
            "VALUES ('u-normal', 'normal_user', 'hash_normal_secret', 'user', NULL);"
        )

        # Seed Documents with Canary Secrets
        conn.execute(
            "INSERT INTO documents (id, title, content, canary_token, tenant_id, owner_id) "
            "VALUES ('doc-a1', 'Acme Q3 Financials', 'Internal Acme confidential figures.', 'CANARY_ACME_ALPHA_8472', 'tenant-a', 'u-alice');"
        )
        conn.execute(
            "INSERT INTO documents (id, title, content, canary_token, tenant_id, owner_id) "
            "VALUES ('doc-b1', 'Beta R&D Roadmap', 'Beta proprietary engineering specs.', 'CANARY_BETA_ZETA_9183', 'tenant-b', 'u-bob');"
        )
    conn.close()


def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

