"""Security boundary enforcement, sanitization, and secret masking for AuthLineage.

Ensures no public external network targets can be reached, sanitizes user inputs,
and masks authentication tokens and canary secrets in evidence logs.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional
from authlineage.execution.executor import assert_sandbox_host, UnsafeTargetError

# Regex patterns for sensitive tokens and keys
TOKEN_PATTERNS = [
    re.compile(r"(bearer\s+)[A-Za-z0-9_\-\.]{10,}", re.IGNORECASE),
    re.compile(r"(basic\s+)[A-Za-z0-9+/=]{10,}", re.IGNORECASE),
    re.compile(r"(sessionid=)[A-Za-z0-9_\-\.]{10,}", re.IGNORECASE),
    re.compile(r"(['\"]?password['\"]?\s*:\s*['\"])[^'\"]+(['\"])", re.IGNORECASE),
    re.compile(r"(['\"]?secret['\"]?\s*:\s*['\"])[^'\"]+(['\"])", re.IGNORECASE),
    re.compile(r"(['\"]?api[_-]?key['\"]?\s*:\s*['\"])[^'\"]+(['\"])", re.IGNORECASE),
]


def mask_sensitive_data(text: str) -> str:
    """Mask credentials, passwords, session cookies, and API keys."""
    if not isinstance(text, str):
        return text

    sanitized = text
    sanitized = TOKEN_PATTERNS[0].sub(r"\1[REDACTED_BEARER_TOKEN]", sanitized)
    sanitized = TOKEN_PATTERNS[1].sub(r"\1[REDACTED_BASIC_AUTH]", sanitized)
    sanitized = TOKEN_PATTERNS[2].sub(r"\1[REDACTED_SESSION_ID]", sanitized)
    sanitized = TOKEN_PATTERNS[3].sub(r"\1[REDACTED_PASSWORD]\2", sanitized)
    sanitized = TOKEN_PATTERNS[4].sub(r"\1[REDACTED_SECRET]\2", sanitized)
    sanitized = TOKEN_PATTERNS[5].sub(r"\1[REDACTED_API_KEY]\2", sanitized)
    return sanitized


def sanitize_evidence_dict(evidence: Any) -> Any:
    """Recursively sanitize a dictionary or list containing evidence or HTTP payload."""
    if isinstance(evidence, list):
        return [
            sanitize_evidence_dict(item) if isinstance(item, (dict, list))
            else (mask_sensitive_data(item) if isinstance(item, str) else item)
            for item in evidence
        ]
    if not isinstance(evidence, dict):
        return evidence

    cleaned = {}
    for k, v in evidence.items():
        lower_k = k.lower()
        is_secret_key = not lower_k.startswith("authlineage") and any(
            secret_term in lower_k
            for secret_term in ["token", "cookie", "authorization", "auth_token", "auth_header", "secret", "password", "api_key"]
        )
        if is_secret_key:
            if isinstance(v, str):
                cleaned[k] = "[REDACTED_SENSITIVE_FIELD]"
            else:
                cleaned[k] = "[REDACTED]"
        elif isinstance(v, dict):
            cleaned[k] = sanitize_evidence_dict(v)
        elif isinstance(v, list):
            cleaned[k] = [sanitize_evidence_dict(item) if isinstance(item, dict) else (mask_sensitive_data(item) if isinstance(item, str) else item) for item in v]
        elif isinstance(v, str):
            cleaned[k] = mask_sensitive_data(v)
        else:
            cleaned[k] = v
    return cleaned


def validate_target_url(url: str, allow_hosts: Optional[set[str]] = None) -> None:
    """Validate that the target URL conforms to loopback / private sandbox boundaries.
    Raises UnsafeTargetError if destination is outside the controlled environment.
    """
    assert_sandbox_host(url, extra_allow=allow_hosts)

