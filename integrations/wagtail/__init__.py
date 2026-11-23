"""Wagtail integration test package."""
from integrations.wagtail.fixtures import (
    create_wagtail_test_app,
    init_wagtail_db,
)

__all__ = ["create_wagtail_test_app", "init_wagtail_db"]

