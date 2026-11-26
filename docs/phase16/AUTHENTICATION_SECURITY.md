# AUTHLINEAGE — AUTHENTICATION & ACCESS CONTROL SECURITY
## Cryptographic Password Hashing, Session Lifecycle, CSRF Defenses & Rate Limiting
**Status:** PRODUCTION SPECIFICATION  
**Version:** 1.0.0-ENTERPRISE  
**Scope:** Identity Security, Token Cryptography & Attack Defenses  

---

## 1. PASSWORD CRYPTOGRAPHY & POLICY

AuthLineage implements industry-standard PBKDF2-HMAC-SHA256 password hashing with dedicated per-user random salt values and high iteration counts to prevent offline dictionary and rainbow table attacks.

### Hashing Specifications
- **Algorithm:** PBKDF2 with HMAC-SHA256 (`hashlib.pbkdf2_hmac`).
- **Salt Generation:** 16 cryptographically random bytes via `secrets.token_hex(16)`.
- **Iteration Count:** 350,000 rounds (OWASP recommended standard for SHA-256).
- **Storage Format:** `pbkdf2:sha256:350000$<salt_hex>$<derived_hash_hex>`.
- **Verification:** Constant-time equality comparison via `hmac.compare_digest` to prevent timing side-channel attacks.

### Enterprise Complexity Policy
Passphrases must satisfy:
1. Minimum length of 10 characters.
2. At least one uppercase ASCII character (`[A-Z]`).
3. At least one lowercase ASCII character (`[a-z]`).
4. At least one numeric digit (`[0-9]`).
5. At least one special symbol (`[!@#$%^&*()_+\-=\[\]{};':\",.<>?/\\|]`).

---

## 2. SESSION LIFECYCLE & TOKEN SECURITY

1. **Token Generation:** 32-byte cryptographically secure random urlsafe token prefixed with `al_sess_`.
2. **Storage:** Only the SHA-256 hash of the session token is persisted in `user_sessions`, ensuring database dump exposure does not reveal active tokens.
3. **Session Expiration:** Default maximum session lifetime is 28,800 seconds (8 hours) with an idle timeout of 1,800 seconds (30 minutes).
4. **Cookie Security Flags:**
   - `HttpOnly`: Strictly prevents client-side script access, blocking XSS token theft.
   - `SameSite=Lax`: Mitigates Cross-Site Request Forgery (CSRF).
   - `Secure`: Transmitted exclusively over encrypted HTTPS connections in production.
5. **Session Revocation:** Logout immediately updates `revoked_at` in `user_sessions`. Enterprise administrators can revoke all active sessions for a compromised account via `revoke_user_sessions(user_id)`.

---

## 3. BRUTE FORCE PROTECTION & ACCOUNT LOCKOUT

- **Tracking Window:** Sliding-window failure tracker (`LoginTracker`) monitoring consecutive failed authentication attempts per user/IP.
- **Threshold:** Maximum 5 failed attempts within a 15-minute window (`AUTHLINEAGE_LOCKOUT_DURATION=900`).
- **Enforcement:** Subsequent authentication attempts are immediately rejected with `429 Too Many Requests` or `401 Unauthorized` indicating remaining lockout duration, even if the correct password is submitted.
- **Reset:** A successful login clears the failure history.

---

## 4. CSRF DEFENSE ARCHITECTURE

State-modifying requests (`POST`, `PUT`, `PATCH`, `DELETE`) authenticated via browser cookies require a valid `X-CSRF-Token` HTTP header matching the cryptographic CSRF token issued upon login. API key authentication using `Authorization: Bearer` or `X-API-Key` headers is immune to cross-site ambient credential injection and does not require CSRF token transmission.
