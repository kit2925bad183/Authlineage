"""Structured JSON Logging & Observability for AuthLineage.

Provides request correlation ID tracing, structured JSON log formatting,
and production-ready log stream management.
"""
from __future__ import annotations

import json
import logging
import sys
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from flask import g, has_request_context, request


class JsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        log_obj: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Inject correlation ID and request info if within Flask request context
        if has_request_context():
            log_obj["correlation_id"] = getattr(g, "correlation_id", None)
            log_obj["method"] = request.method
            log_obj["path"] = request.path
            log_obj["remote_addr"] = request.remote_addr
            if hasattr(g, "workspace_id"):
                log_obj["workspace_id"] = g.workspace_id

        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_obj)


def setup_logging(level: int = logging.INFO, json_format: bool = False) -> None:
    """Configure root and application loggers."""
    root = logging.getLogger()
    root.setLevel(level)

    # Clear existing handlers
    for h in root.handlers[:]:
        root.removeHandler(h)

    handler = logging.StreamHandler(sys.stdout)
    if json_format:
        handler.setFormatter(JsonFormatter())
    else:
        fmt = "%(asctime)s [%(levelname)s] [%(name)s] %(message)s"
        handler.setFormatter(logging.Formatter(fmt))

    root.addHandler(handler)


def get_correlation_id() -> str:
    """Get active correlation ID from request context or generate a new one."""
    if has_request_context():
        if not hasattr(g, "correlation_id") or not g.correlation_id:
            cid = request.headers.get("X-Correlation-ID") or f"req-{uuid.uuid4().hex[:12]}"
            g.correlation_id = cid
        return g.correlation_id
    return f"ctx-{uuid.uuid4().hex[:12]}"

