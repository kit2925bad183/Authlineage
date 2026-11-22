"""Host security and sandbox isolation enforcement.

Guarantees that authorization probes are strictly confined to local, private,
and loopback sandbox destinations, categorically refusing public internet egress.
"""
from __future__ import annotations

import ipaddress
import socket
from typing import Optional, Set
from urllib.parse import urlparse

from authlineage.execution.exceptions import UnsafeTargetError

# Blocked cloud metadata IPs and sensitive hostnames
_FORBIDDEN_HOSTS: Set[str] = {
    "169.254.169.254",
    "metadata.google.internal",
    "100.100.100.200",
    "metadata.internal",
}


def assert_sandbox_host(url: str, extra_allow: Optional[Set[str]] = None) -> None:
    """Pre-flight destination validation before EVERY HTTP request.
    
    Raises:
        UnsafeTargetError: If the target destination is public, non-private,
                           unresolvable, or matches cloud metadata addresses.
    """
    if not url or not isinstance(url, str):
        raise UnsafeTargetError(f"Invalid URL: {url!r}")

    parsed = urlparse(url)
    host = parsed.hostname
    if host is None:
        raise UnsafeTargetError(f"No hostname in target URL: '{url}'")

    cleaned_host = host.strip().lower()
    if extra_allow and cleaned_host in extra_allow:
        return

    # 1. Reject known cloud metadata hostnames immediately
    if cleaned_host in _FORBIDDEN_HOSTS:
        raise UnsafeTargetError(f"Target '{cleaned_host}' is a prohibited cloud metadata destination.")

    # 2. Check if the host is already a valid IP literal
    try:
        ip = ipaddress.ip_address(cleaned_host)
    except ValueError:
        # Host is a domain name; resolve it to IP to prevent DNS bypass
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


def validate_redirect_target(original_url: str, redirect_url: str, extra_allow: Optional[Set[str]] = None) -> str:
    """Validates that an HTTP redirect destination independently satisfies sandbox security constraints."""
    assert_sandbox_host(redirect_url, extra_allow=extra_allow)
    return redirect_url

