"""Centralized Configuration & Environment Validation for AuthLineage.

Provides typed, production-ready configuration settings loaded from environment
variables with sensible defaults for local development and strict validation
for staging and production deployments.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Set

ROOT_DIR = Path(__file__).resolve().parent.parent


@dataclass
class AppConfig:
    """Enterprise Application Configuration for AuthLineage."""

    # Environment
    environment: str = field(
        default_factory=lambda: os.getenv("AUTHLINEAGE_ENV", os.getenv("FLASK_ENV", "development")).lower()
    )
    port: int = field(
        default_factory=lambda: int(os.getenv("PORT", "5000"))
    )
    host: str = field(
        default_factory=lambda: os.getenv("HOST", "0.0.0.0" if os.getenv("AUTHLINEAGE_ENV") == "production" else "127.0.0.1")
    )

    # Security Keys
    secret_key: str = field(
        default_factory=lambda: os.getenv("AUTHLINEAGE_SECRET_KEY", "dev-insecure-secret-key-change-in-production-auth-2026")
    )
    secret_salt: str = field(
        default_factory=lambda: os.getenv("AUTHLINEAGE_SECRET_SALT", "authlineage-production-salt-2026")
    )

    # Database
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "AUTHLINEAGE_DATABASE_URL",
            os.getenv("DATABASE_URL", f"sqlite:///{ROOT_DIR / 'authlineage.db'}")
        )
    )

    # Authentication & Sessions
    enforce_auth: bool = field(
        default_factory=lambda: os.getenv("AUTHLINEAGE_ENFORCE_AUTH", "false").lower() in ("true", "1", "yes")
    )
    enforce_csrf: bool = field(
        default_factory=lambda: os.getenv("AUTHLINEAGE_ENFORCE_CSRF", "false").lower() in ("true", "1", "yes")
    )
    session_lifetime_seconds: int = field(
        default_factory=lambda: int(os.getenv("AUTHLINEAGE_SESSION_LIFETIME", "28800"))  # 8 hours
    )
    session_idle_timeout_seconds: int = field(
        default_factory=lambda: int(os.getenv("AUTHLINEAGE_SESSION_IDLE_TIMEOUT", "1800"))  # 30 mins
    )
    max_login_attempts: int = field(
        default_factory=lambda: int(os.getenv("AUTHLINEAGE_MAX_LOGIN_ATTEMPTS", "5"))
    )
    lockout_duration_seconds: int = field(
        default_factory=lambda: int(os.getenv("AUTHLINEAGE_LOCKOUT_DURATION", "900"))  # 15 mins
    )

    # Rate Limiting
    rate_limit_max_requests: int = field(
        default_factory=lambda: int(os.getenv("AUTHLINEAGE_RATE_LIMIT_MAX", "500"))
    )
    rate_limit_window_seconds: int = field(
        default_factory=lambda: int(os.getenv("AUTHLINEAGE_RATE_LIMIT_WINDOW", "60"))
    )

    # Background Jobs
    max_job_workers: int = field(
        default_factory=lambda: int(os.getenv("AUTHLINEAGE_JOB_WORKERS", "4"))
    )
    max_job_retries: int = field(
        default_factory=lambda: int(os.getenv("AUTHLINEAGE_MAX_JOB_RETRIES", "3"))
    )
    job_timeout_seconds: int = field(
        default_factory=lambda: int(os.getenv("AUTHLINEAGE_JOB_TIMEOUT", "300"))  # 5 mins
    )

    # Sandbox Boundaries
    allowed_sandbox_hosts: Set[str] = field(
        default_factory=lambda: set(
            filter(None, [h.strip() for h in os.getenv("AUTHLINEAGE_ALLOWED_HOSTS", "localhost,127.0.0.1,::1").split(",")])
        )
    )
    max_request_body_bytes: int = 1_048_576      # 1 MB
    max_response_body_bytes: int = 5_242_880     # 5 MB

    # Observability & Logging
    log_json: bool = field(
        default_factory=lambda: os.getenv("AUTHLINEAGE_LOG_JSON", "false").lower() in ("true", "1", "yes")
    )
    log_level: str = field(
        default_factory=lambda: os.getenv("AUTHLINEAGE_LOG_LEVEL", "INFO").upper()
    )

    # Demo Mode & Default Accounts
    demo_mode: bool = field(
        default_factory=lambda: os.getenv("DEMO_MODE", os.getenv("AUTHLINEAGE_DEMO_MODE", "true")).lower() in ("true", "1", "yes")
    )
    demo_admin_email: str = field(
        default_factory=lambda: os.getenv("DEMO_ADMIN_EMAIL", "admin@authlineage.org")
    )
    demo_admin_password: str = field(
        default_factory=lambda: os.getenv("DEMO_ADMIN_PASSWORD", "AuthLineageAdmin2026!")
    )
    demo_user_email: str = field(
        default_factory=lambda: os.getenv("DEMO_USER_EMAIL", "user@authlineage.org")
    )
    demo_user_password: str = field(
        default_factory=lambda: os.getenv("DEMO_USER_PASSWORD", "AuthLineageUser2026!")
    )

    @property
    def is_production(self) -> bool:
        return self.environment in ("production", "prod")

    @property
    def is_testing(self) -> bool:
        return self.environment in ("testing", "test")

    def validate(self) -> List[str]:
        """Validate configuration settings for production safety. Returns list of errors."""
        errors: List[str] = []
        if self.is_production:
            if "insecure" in self.secret_key or len(self.secret_key) < 32:
                errors.append("AUTHLINEAGE_SECRET_KEY must be a cryptographically strong secret at least 32 characters in production.")
            if self.secret_salt == "authlineage-production-salt-2026":
                errors.append("AUTHLINEAGE_SECRET_SALT must be customized with a unique salt in production.")
            if not self.enforce_auth:
                errors.append("AUTHLINEAGE_ENFORCE_AUTH should be true in production environments.")
        return errors


# Singleton application configuration instance
config = AppConfig()
