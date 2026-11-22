"""Unit tests for the 5-category authorization effect oracle (Phase 4 §D2).

Verifies strict priority classification:
  1. AUTHN_FAIL (401)
  2. APP_ERROR (5xx, timeout, execution failure)
  3. ALLOWED_EFFECT (verified canary disclosure, mutation, deletion)
  4. AUTHZ_DENY (403, denial fingerprints, 404 when control has effect)
  5. INCONCLUSIVE (insufficient evidence; 200 without verified effect is strictly INCONCLUSIVE)
"""
import base64
import pytest

from authlineage.execution.targets import Observation
from authlineage.oracle.effects import (
    deletion_effects,
    differential_leakage_effects,
    disclosure_effects,
    mutation_effects,
)
from authlineage.oracle.fingerprints import matches_denial_fingerprint, matches_error_fingerprint
from authlineage.oracle.oracle import OracleResult, classify


CANARY = "SECRET_CANARY_TOKEN_9876543210_XYZ"
TARGET_ID = "doc-alpha-123"


def _make_obs(status: int = 200, body: str = "{}", error: str = "") -> Observation:
    return Observation(
        status=status,
        headers={"content-type": "application/json"},
        body_text=body,
        duration_ms=12.5,
        error=error,
    )


class TestOracleClassificationPriorities:
    """Tests the 5 classification categories and their strict priority evaluation."""

    def test_authn_fail_on_401(self):
        """Status 401 must return AUTHN_FAIL even if canary token happens to appear."""
        attack = _make_obs(status=401, body=f'{{"error": "Unauthorized", "token": "{CANARY}"}}')
        control = _make_obs(status=200, body=f'{{"data": "{CANARY}"}}')

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=None,
            target_id=TARGET_ID,
        )

        assert result.category == "AUTHN_FAIL"
        assert not result.allowed
        assert not result.denied

    def test_authn_fail_on_auth_error_flag(self):
        """Observation marked with error='AUTHN' returns AUTHN_FAIL."""
        attack = _make_obs(status=0, body="", error="AUTHN")
        control = _make_obs(status=200, body=f'{{"data": "{CANARY}"}}')

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=None,
            target_id=TARGET_ID,
        )

        assert result.category == "AUTHN_FAIL"

    def test_app_error_on_500(self):
        """Status 500 returns APP_ERROR."""
        attack = _make_obs(status=500, body='{"error": "Internal Server Error"}')
        control = _make_obs(status=200, body=f'{{"data": "{CANARY}"}}')

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=None,
            target_id=TARGET_ID,
        )

        assert result.category == "APP_ERROR"
        assert not result.allowed

    def test_app_error_on_timeout_or_connection(self):
        """Timeout or connection failure returns APP_ERROR."""
        attack = _make_obs(status=0, body="", error="TIMEOUT")
        control = _make_obs(status=200, body=f'{{"data": "{CANARY}"}}')

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=None,
            target_id=TARGET_ID,
        )

        assert result.category == "APP_ERROR"

    def test_app_error_on_crash_traceback_in_body(self):
        """Internal server error traceback in body returns APP_ERROR."""
        attack = _make_obs(status=200, body="Traceback (most recent call last):\nZeroDivisionError: division by zero")
        control = _make_obs(status=200, body=f'{{"data": "{CANARY}"}}')

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=None,
            target_id=TARGET_ID,
        )

        assert result.category == "APP_ERROR"

    def test_allowed_effect_on_plaintext_canary_disclosure(self):
        """Plaintext canary presence in attack body yields ALLOWED_EFFECT."""
        attack = _make_obs(status=200, body=f'{{"secret": "{CANARY}", "id": "{TARGET_ID}"}}')
        control = _make_obs(status=200, body=f'{{"secret": "{CANARY}", "id": "{TARGET_ID}"}}')

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=None,
            target_id=TARGET_ID,
        )

        assert result.category == "ALLOWED_EFFECT"
        assert result.allowed
        assert any(e["type"] == "canary_disclosure" and e["encoding"] == "plain" for e in result.effects)

    def test_allowed_effect_on_base64_canary_disclosure(self):
        """Base64 encoded canary presence in attack body yields ALLOWED_EFFECT."""
        b64 = base64.b64encode(CANARY.encode()).decode()
        attack = _make_obs(status=200, body=f'{{"encoded_data": "{b64}"}}')
        control = _make_obs(status=200, body=f'{{"secret": "{CANARY}"}}')

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=None,
            target_id=TARGET_ID,
        )

        assert result.category == "ALLOWED_EFFECT"
        assert any(e["type"] == "canary_disclosure" and e["encoding"] == "base64" for e in result.effects)

    def test_allowed_effect_on_hex_canary_disclosure(self):
        """Hexadecimal encoded canary presence in attack body yields ALLOWED_EFFECT."""
        hex_token = CANARY.encode().hex()
        attack = _make_obs(status=200, body=f'{{"hex_dump": "{hex_token}"}}')
        control = _make_obs(status=200, body=f'{{"secret": "{CANARY}"}}')

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=None,
            target_id=TARGET_ID,
        )

        assert result.category == "ALLOWED_EFFECT"
        assert any(e["type"] == "canary_disclosure" and e["encoding"] == "hex" for e in result.effects)

    def test_allowed_effect_on_unauthorized_mutation(self):
        """Store diff indicating modified target document yields ALLOWED_EFFECT."""
        attack = _make_obs(status=204, body="")
        control = _make_obs(status=204, body="")
        diff = {
            "changed": [{"id": TARGET_ID, "columns": ["title", "status"]}],
            "deleted": [],
        }

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=diff,
            target_id=TARGET_ID,
        )

        assert result.category == "ALLOWED_EFFECT"
        assert any(e["type"] == "unauthorized_mutation" and e["target_id"] == TARGET_ID for e in result.effects)

    def test_allowed_effect_on_unauthorized_deletion(self):
        """Store diff indicating deleted target document yields ALLOWED_EFFECT."""
        attack = _make_obs(status=200, body='{"deleted": true}')
        control = _make_obs(status=200, body='{"deleted": true}')
        diff = {
            "changed": [],
            "deleted": [TARGET_ID],
        }

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=diff,
            target_id=TARGET_ID,
        )

        assert result.category == "ALLOWED_EFFECT"
        assert any(e["type"] == "unauthorized_deletion" and e["target_id"] == TARGET_ID for e in result.effects)

    def test_authz_deny_on_403(self):
        """Status 403 Forbidden is classified as AUTHZ_DENY."""
        attack = _make_obs(status=403, body='{"error": "Forbidden", "detail": "Access denied"}')
        control = _make_obs(status=200, body=f'{{"secret": "{CANARY}"}}')

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=None,
            target_id=TARGET_ID,
        )

        assert result.category == "AUTHZ_DENY"
        assert result.denied

    def test_authz_deny_on_denial_fingerprint(self):
        """Denial message in 200/400 body (e.g. 'permission denied') is classified as AUTHZ_DENY."""
        attack = _make_obs(status=200, body='{"message": "Permission denied: user does not have owner role"}')
        control = _make_obs(status=200, body=f'{{"secret": "{CANARY}"}}')

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=None,
            target_id=TARGET_ID,
        )

        assert result.category == "AUTHZ_DENY"
        assert result.denied

    def test_authz_deny_on_404_when_control_reveals_resource_exists(self):
        """Status 404 on attack probe when legitimate control probe confirms resource existence.
        
        This guards against existence disclosure and stealth 404 responses.
        """
        attack = _make_obs(status=404, body='{"error": "Resource not found"}')
        control = _make_obs(status=200, body=f'{{"secret": "{CANARY}", "id": "{TARGET_ID}"}}')

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=None,
            target_id=TARGET_ID,
        )

        assert result.category == "AUTHZ_DENY"
        assert result.denied

    def test_inconclusive_on_bare_200_without_effect(self):
        """Status 200 with no canary disclosure and no state diff MUST return INCONCLUSIVE.
        
        Critical research integrity rule: A 200 response alone does NOT constitute an ALLOWED_EFFECT.
        """
        attack = _make_obs(status=200, body='{"status": "ok", "items": []}')
        control = _make_obs(status=200, body=f'{{"secret": "{CANARY}"}}')

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=None,
            target_id=TARGET_ID,
        )

        assert result.category == "INCONCLUSIVE"
        assert not result.allowed
        assert not result.denied

    def test_inconclusive_on_404_when_control_also_404(self):
        """If control is also 404, the resource simply does not exist -> INCONCLUSIVE."""
        attack = _make_obs(status=404, body="Not Found")
        control = _make_obs(status=404, body="Not Found")

        result = classify(
            attack=attack,
            control=control,
            canary=CANARY,
            diff=None,
            target_id=TARGET_ID,
        )

        assert result.category == "INCONCLUSIVE"


class TestDifferentialLeakage:
    """Tests existence/count differential leakage oracle checks."""

    def test_status_disparity_leakage(self):
        """403 on existing resource vs 404 on absent resource constitutes existence leakage."""
        exists_obs = _make_obs(status=403, body="Forbidden")
        not_exists_obs = _make_obs(status=404, body="Not Found")

        effects = differential_leakage_effects(exists_obs, not_exists_obs)
        assert len(effects) == 1
        assert effects[0]["type"] == "existence_leakage"
        assert effects[0]["subtype"] == "status_disparity"

    def test_no_leakage_when_both_return_404(self):
        """Uniform 404 prevents existence inference."""
        obs1 = _make_obs(status=404, body="Not Found")
        obs2 = _make_obs(status=404, body="Not Found")

        effects = differential_leakage_effects(obs1, obs2)
        assert len(effects) == 0

