"""Exceptions for Content-Addressed Evidence Storage (Phase 7 §3)."""
from __future__ import annotations


class StorageError(Exception):
    """Base exception for evidence storage errors."""


class RecordNotFoundError(StorageError):
    """Raised when a requested content hash does not exist in the store."""


class HashMismatchError(StorageError):
    """Raised when record content does not match its expected content address hash."""


class InvalidRecordError(StorageError):
    """Raised when record structure, schema version, or required fields are invalid."""


class PathTraversalError(StorageError):
    """Raised when a content hash or identifier attempts directory traversal."""


class SecretExposureError(StorageError):
    """Raised when an unredacted credential, session cookie, or secret token is detected."""

