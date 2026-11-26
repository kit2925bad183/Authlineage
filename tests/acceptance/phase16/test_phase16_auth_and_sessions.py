"""Phase 16 Acceptance Tests: Multi-User Authentication, Sessions, Password Security & Lockout."""
import pytest
import time
from authlineage.security.auth import (
    hash_password,
    verify_password,
    validate_password_strength,
    register_user,
    login_user,
    logout_session,
    revoke_user_sessions,
    authenticate_token,
    login_tracker,
)
from authlineage.storage.db import db, _utcnow


def test_password_hashing_and_verification():
    raw = "SuperSecret#2026!Pass"
    h = hash_password(raw)
    assert h.startswith("pbkdf2:sha256:350000$")
    assert verify_password(raw, h) is True
    assert verify_password("WrongPassword123!", h) is False
    assert verify_password("", h) is False


def test_password_complexity_policy():
    # Too short (<10 chars)
    ok, err = validate_password_strength("Short#1a")
    assert ok is False
    assert "at least 10" in err

    # Missing uppercase
    ok, err = validate_password_strength("lowercase123#!")
    assert ok is False
    assert "uppercase" in err

    # Missing lowercase
    ok, err = validate_password_strength("UPPERCASE123#!")
    assert ok is False
    assert "lowercase" in err

    # Missing digit
    ok, err = validate_password_strength("NoDigitsHere#!")
    assert ok is False
    assert "digit" in err

    # Missing special character
    ok, err = validate_password_strength("NoSpecialChar123")
    assert ok is False
    assert "special character" in err

    # Fully valid
    ok, err = validate_password_strength("Enterprise#Secured123")
    assert ok is True
    assert err is None


def test_user_registration_and_duplicate_prevention():
    email = f"analyst_{int(time.time()*1000)}@enterprise.io"
    user_data, err = register_user(
        email=email,
        password="SecurePass#9876",
        full_name="Security Analyst",
        role="SECURITY_ANALYST",
    )
    assert err is None
    assert user_data["email"] == email
    assert user_data["role"] == "SECURITY_ANALYST"
    assert user_data["workspace_id"] is not None

    # Attempt duplicate registration with same email
    dup_data, dup_err = register_user(
        email=email,
        password="SecurePass#9876",
        full_name="Duplicate Analyst",
    )
    assert dup_data is None
    assert "already registered" in dup_err


def test_login_success_and_session_lifecycle():
    email = f"engineer_{int(time.time()*1000)}@enterprise.io"
    password = "MyComplexPassword@123"
    reg_user, _ = register_user(email=email, password=password, full_name="Lead Engineer", role="DEVELOPER")

    # Login with valid credentials
    user_info, token, err = login_user(email, password, ip_address="127.0.0.1")
    assert err is None
    assert token is not None
    assert token.startswith("al_sess_")
    assert user_info["email"] == email
    assert user_info["csrf_token"] is not None

    # Authenticate via session token
    user_ctx = authenticate_token(token)
    assert user_ctx is not None
    assert user_ctx.email == email
    assert user_ctx.role == "DEVELOPER"
    assert user_ctx.is_authenticated is True

    # Logout / revoke session
    logged_out = logout_session(token)
    assert logged_out is True

    # Authenticate after logout must fail
    user_ctx_after = authenticate_token(token)
    assert user_ctx_after is None


def test_account_lockout_on_consecutive_failures():
    email = f"target_{int(time.time()*1000)}@enterprise.io"
    password = "TargetPassword#123"
    register_user(email=email, password=password, full_name="Target User")

    # Reset tracker for clean state
    login_tracker.reset(email)

    # 4 bad attempts
    for _ in range(4):
        _, _, err = login_user(email, "WrongPassword#123")
        assert "attempt(s) remaining" in err

    # 5th bad attempt triggers lockout
    _, _, err = login_user(email, "WrongPassword#123")
    assert "Account locked" in err

    # Even with correct password, login must be blocked while locked
    _, _, locked_err = login_user(email, password)
    assert "temporarily locked" in locked_err

    # Reset tracker restores access
    login_tracker.reset(email)
    user_info, token, ok_err = login_user(email, password)
    assert ok_err is None
    assert token is not None
