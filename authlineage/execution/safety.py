"""Host security, sandbox isolation enforcement, and DNS-rebinding protection.

Guarantees that authorization probes are strictly confined to local, private,
and loopback sandbox destinations, categorically refusing public internet egress,
metadata IP exfiltration, and unapproved redirects.
"""
from __future__ import annotations

import ipaddress
import re
import socket
import threading
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Set
from urllib.parse import urlparse

from authlineage.execution.exceptions import (
    DNSRebindingError,
    PayloadSizeExceededError,
    RedirectSecurityError,
    UnsafeTargetError,
)

# Prohibited cloud metadata IPs and sensitive hostnames (AWS, GCP, Azure, OpenStack)
_FORBIDDEN_HOSTS: Set[str] = {
    "169.254.169.254",
    "169.254.170.2",
    "metadata.google.internal",
    "metadata.internal",
    "100.100.100.200",
    "instance-data",
    "0.0.0.0",
    "::",
}

# Sensitive credential header patterns to redact in evidence and telemetry
_SENSITIVE_HEADER_KEYS: Set[str] = {
    "authorization",
    "cookie",
    "set-cookie",
    "x-api-key",
    "api-key",
    "token",
    "x-auth-token",
    "secret",
    "session",
    "sessionid",
    "proxy-authorization",
}


@dataclass
class SecurityConfig:
    """Security configuration parameters for the execution sandbox."""
    allowed_schemes: Set[str] = field(default_factory=lambda: {"http", "https"})
    allowed_hosts: Optional[Set[str]] = None
    allowed_ports: Optional[Set[int]] = None
    allow_redirects: bool = False
    max_redirects: int = 3
    connect_timeout_s: float = 3.0
    read_timeout_s: float = 5.0
    total_timeout_s: float = 10.0
    max_request_body_bytes: int = 1_048_576      # 1 MB
    max_response_body_bytes: int = 5_242_880     # 5 MB
    max_probes: Optional[int] = None
    min_probe_interval_s: float = 0.005
    redact_credentials: bool = True


class DNSRebindingGuard:
    """Thread-safe DNS pin tracker to detect and prevent DNS-rebinding attacks."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._pinned_ips: Dict[str, Set[str]] = {}

    def check_and_pin(self, hostname: str, ip_str: str) -> None:
        """Pins the resolved IP for a hostname; raises if an unexpected IP mutation occurs."""
        with self._lock:
            if hostname not in self._pinned_ips:
                self._pinned_ips[hostname] = {ip_str}
                return

            # If the IP changed to an unexpected or external address, reject
            known = self._pinned_ips[hostname]
            if ip_str not in known:
                # Validate the new IP is still strictly local/private
                ip_obj = ipaddress.ip_address(ip_str)
                if not (ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local):
                    raise DNSRebindingError(
                        f"DNS rebinding detected for host '{hostname}': mutated from {known} to public IP {ip_str}"
                    )
                self._pinned_ips[hostname].add(ip_str)

    def reset(self) -> None:
        with self._lock:
            self._pinned_ips.clear()


# Global singleton guard
_GLOBAL_DNS_GUARD = DNSRebindingGuard()


def assert_sandbox_host(
    url: str,
    extra_allow: Optional[Set[str]] = None,
    config: Optional[SecurityConfig] = None,
) -> None:
    """Pre-flight destination validation before EVERY HTTP request.

    Raises:
        UnsafeTargetError: If the target destination is public, non-private,
                           unresolvable, or matches cloud metadata addresses.
        DNSRebindingError: If DNS resolution changes from an approved to an unapproved address.
    """
    if not url or not isinstance(url, str):
        raise UnsafeTargetError(f"Invalid URL: {url!r}")

    parsed = urlparse(url)
    host = parsed.hostname
    if host is None:
        raise UnsafeTargetError(f"No hostname in target URL: '{url}'")

    scheme = parsed.scheme.lower()
    allowed_schemes = config.allowed_schemes if config else {"http", "https"}
    if scheme not in allowed_schemes:
        raise UnsafeTargetError(f"Prohibited URL scheme '{scheme}' in URL '{url}'. Allowed: {allowed_schemes}")

    cleaned_host = host.strip().lower()

    # Explicit allowlist check
    if extra_allow and cleaned_host in extra_allow:
        return
    if config and config.allowed_hosts and cleaned_host in config.allowed_hosts:
        return

    # Port validation if configured
    if config and config.allowed_ports and parsed.port is not None:
        if parsed.port not in config.allowed_ports:
            raise UnsafeTargetError(
                f"Prohibited port {parsed.port} in '{url}'. Allowed sandbox ports: {config.allowed_ports}"
            )

    # 1. Reject known cloud metadata hostnames immediately
    if cleaned_host in _FORBIDDEN_HOSTS:
        raise UnsafeTargetError(f"Target '{cleaned_host}' is a prohibited cloud metadata destination.")

    # 2. Check if host is already a valid IP literal
    try:
        ip = ipaddress.ip_address(cleaned_host)
        resolved_ip_str = str(ip)
    except ValueError:
        # Host is a domain name; resolve to IP to prevent DNS bypass
        try:
            resolved_ip_str = socket.gethostbyname(cleaned_host)
            ip = ipaddress.ip_address(resolved_ip_str)
        except Exception as exc:
            # Fail closed on DNS resolution error
            raise UnsafeTargetError(f"Cannot resolve host '{cleaned_host}' to verify sandbox safety: {exc}") from exc

    # 3. Check for metadata IP in resolved address
    if str(ip) in _FORBIDDEN_HOSTS:
        raise UnsafeTargetError(f"Resolved IP '{ip}' is a prohibited cloud metadata address.")

    # 4. Strict network perimeter: only loopback, RFC 1918 private, or link-local allowed
    if not (ip.is_private or ip.is_loopback or ip.is_link_local):
        raise UnsafeTargetError(
            f"Refusing to probe non-sandbox host '{cleaned_host}' (resolved to public IP {ip}). "
            "Probes may only target local/sandbox environments (SECURITY.md)."
        )

    # 5. DNS Rebinding validation
    _GLOBAL_DNS_GUARD.check_and_pin(cleaned_host, resolved_ip_str)


def validate_redirect_target(
    original_url: str,
    redirect_url: str,
    extra_allow: Optional[Set[str]] = None,
    config: Optional[SecurityConfig] = None,
    hop_count: int = 1,
) -> str:
    """Validates that an HTTP redirect destination independently satisfies sandbox security constraints."""
    if config:
        if not config.allow_redirects:
            raise RedirectSecurityError(
                f"Redirect from '{original_url}' to '{redirect_url}' rejected: redirects are disabled by sandbox policy."
            )
        if hop_count > config.max_redirects:
            raise RedirectSecurityError(
                f"Redirect limit exceeded: hop {hop_count} exceeds maximum allowed ({config.max_redirects})."
            )

    orig_parsed = urlparse(original_url)
    redir_parsed = urlparse(redirect_url)

    # Prevent scheme escalation (e.g. http -> file/ftp)
    if orig_parsed.scheme.lower() != redir_parsed.scheme.lower():
        raise RedirectSecurityError(
            f"Redirect scheme change from '{orig_parsed.scheme}' to '{redir_parsed.scheme}' is prohibited."
        )

    assert_sandbox_host(redirect_url, extra_allow=extra_allow, config=config)
    return redirect_url


def redact_headers(headers: Dict[str, str]) -> Dict[str, str]:
    """Redacts authentication tokens, cookies, and secret headers from recorded observations."""
    sanitized: Dict[str, str] = {}
    for k, v in headers.items():
        if k.lower() in _SENSITIVE_HEADER_KEYS:
            sanitized[k] = "[REDACTED]"
        else:
            sanitized[k] = v
    return sanitized


def check_request_payload_size(body: Optional[Any], max_bytes: int = 1_048_576) -> None:
    """Ensures request payload does not exceed configured safety size threshold."""
    if body is None:
        return
    import json
    if isinstance(body, (dict, list)):
        payload_bytes = len(json.dumps(body).encode("utf-8"))
    elif isinstance(body, str):
        payload_bytes = len(body.encode("utf-8"))
    elif isinstance(body, bytes):
        payload_bytes = len(body)
    else:
        payload_bytes = 0

    if payload_bytes > max_bytes:
        raise PayloadSizeExceededError(
            f"Request payload size ({payload_bytes} bytes) exceeds maximum allowable ({max_bytes} bytes)."
        )
