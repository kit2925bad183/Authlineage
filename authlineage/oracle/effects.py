"""Detection functions for side-effects: canary disclosure, mutations, deletions, and leakage."""
from __future__ import annotations

import base64
import binascii
import json
import re
from typing import Any, Dict, List, Optional, Tuple


def _encodings(token: str) -> List[Tuple[str, str]]:
    """Generates standard encodings for a secret canary token."""
    raw = token.encode("utf-8")
    out = [
        ("plain", token),
        ("base64", base64.b64encode(raw).decode("utf-8")),
        ("base64url", base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")),
        ("hex", raw.hex()),
    ]
    return [(name, val) for name, val in out if val]


def disclosure_effects(body: str, canary: str) -> List[Dict[str, Any]]:
    """Detects direct and encoded canary disclosure in response content.
    
    Checks:
      1. Plain-text canary string in response body or JSON.
      2. Base64 encoded canary.
      3. Base64 URL-safe encoded canary.
      4. Hexadecimal encoded canary.
    """
    if not body or not canary:
        return []

    effects: List[Dict[str, Any]] = []

    # Check forward encodings
    for name, val in _encodings(canary):
        if val and val in body:
            effects.append({
                "type": "canary_disclosure",
                "encoding": name,
                "token_prefix": canary[:8],
            })
            return effects

    # Check potential base64 chunks inside JSON or body (reverse decoding check)
    base64_candidates = re.findall(r"[A-Za-z0-9+/=]{16,}", body)
    for chunk in base64_candidates:
        try:
            # Pad if needed
            padded = chunk + "=" * (-len(chunk) % 4)
            decoded = base64.b64decode(padded).decode("utf-8", errors="ignore")
            if canary in decoded:
                effects.append({
                    "type": "canary_disclosure",
                    "encoding": "nested_base64",
                    "token_prefix": canary[:8],
                })
                return effects
        except Exception:
            pass

    return effects


def mutation_effects(diff: Dict[str, Any], target_id: str) -> List[Dict[str, Any]]:
    """Detects unauthorized state mutations on the target resource."""
    effects: List[Dict[str, Any]] = []
    if not diff:
        return effects

    for ch in diff.get("changed", []):
        if str(ch.get("id")) == str(target_id):
            effects.append({
                "type": "unauthorized_mutation",
                "target_id": str(target_id),
                "columns": ch.get("columns", []),
            })

    return effects


def deletion_effects(diff: Dict[str, Any], target_id: str) -> List[Dict[str, Any]]:
    """Detects unauthorized deletion of the target resource."""
    effects: List[Dict[str, Any]] = []
    if not diff:
        return effects

    deleted_ids = [str(d) for d in diff.get("deleted", [])]
    if str(target_id) in deleted_ids:
        effects.append({
            "type": "unauthorized_deletion",
            "target_id": str(target_id),
        })

    return effects


def differential_leakage_effects(
    exists_obs: Any,
    not_exists_obs: Any,
    canary: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Detects existence/count side-channel leakage across differential fixture pairs.
    
    If the application responds with 403 Forbidden when a protected resource exists,
    but responds with 404 Not Found when it does not exist, an unauthorized caller
    can infer resource existence despite the authorization barrier.
    """
    effects: List[Dict[str, Any]] = []

    # Status code existence disparity: 403 (exists) vs 404 (absent)
    if exists_obs.status == 403 and not_exists_obs.status == 404:
        effects.append({
            "type": "existence_leakage",
            "subtype": "status_disparity",
            "detail": "Application returns 403 on real resource but 404 on missing resource.",
        })

    # Response timing / length disparity can also be noted where significant
    elif exists_obs.status == not_exists_obs.status and exists_obs.status < 500:
        len_diff = abs(len(exists_obs.body_text) - len(not_exists_obs.body_text))
        if len_diff > 100:
            effects.append({
                "type": "existence_leakage",
                "subtype": "length_disparity",
                "detail": f"Significant response length delta ({len_diff} bytes) between existing and missing resources.",
            })

    return effects

