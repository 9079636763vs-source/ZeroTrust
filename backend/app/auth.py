import base64
import hashlib
import hmac
import json
import secrets
import time
from enum import Enum

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.config import settings
from backend.app.database import get_connection


class DashboardRole(str, Enum):
    ADMIN = "ADMIN"
    SOC_ANALYST = "SOC_ANALYST"
    VIEWER = "VIEWER"


_bearer = HTTPBearer(auto_error=False)


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240_000)
    return "pbkdf2_sha256$240000$" + _b64(salt) + "$" + _b64(digest)


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, rounds, salt_text, digest_text = encoded.split("$")
        iterations = int(rounds)
        if scheme != "pbkdf2_sha256" or not 100_000 <= iterations <= 2_000_000:
            return False
        expected = _unb64(digest_text)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), _unb64(salt_text), iterations)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def _is_supported_password_hash(encoded: object) -> bool:
    if not isinstance(encoded, str):
        return False
    try:
        scheme, rounds, salt_text, digest_text = encoded.split("$")
        iterations = int(rounds)
        salt = _unb64(salt_text)
        digest = _unb64(digest_text)
        return scheme == "pbkdf2_sha256" and 100_000 <= iterations <= 2_000_000 and len(salt) >= 16 and len(digest) == 32
    except (ValueError, TypeError):
        return False


def _configured_users() -> dict[str, tuple[DashboardRole, str]]:
    try:
        raw_users = json.loads(settings.dashboard_users_json)
    except (TypeError, ValueError):
        return {}
    if not isinstance(raw_users, dict):
        return {}
    users: dict[str, tuple[DashboardRole, str]] = {}
    for username, entry in raw_users.items():
        if not isinstance(username, str) or not username or not isinstance(entry, dict):
            continue
        try:
            role = DashboardRole(entry.get("role"))
        except (TypeError, ValueError):
            continue
        password_hash = entry.get("password_hash")
        if _is_supported_password_hash(password_hash):
            users[username] = (role, password_hash)
    return users


def validate_auth_configuration() -> None:
    """Fail startup unless signing and dashboard account configuration are safe."""
    secret = settings.auth_signing_secret.strip()
    if len(secret) < 32 or secret.lower() in {
        "development-only-change-me", "change-me", "changeme", "secret"
    } or any(marker in secret.lower() for marker in ("replace", "placeholder", "<", ">")):
        raise RuntimeError("ZT_AUTH_SIGNING_SECRET must be configured with at least 32 characters of random data.")
    audit_secret = settings.audit_checkpoint_secret.strip()
    if len(audit_secret) < 32 or audit_secret.lower() in {
        "development-only-change-me", "change-me", "changeme", "secret"
    } or any(marker in audit_secret.lower() for marker in ("replace", "placeholder", "<", ">")):
        raise RuntimeError("ZT_AUDIT_CHECKPOINT_SECRET must be configured with at least 32 characters of random data.")
    if not 1 <= settings.auth_token_ttl_minutes <= 1440:
        raise RuntimeError("ZT_AUTH_TOKEN_TTL_MINUTES must be between 1 and 1440.")
    if not _configured_users():
        raise RuntimeError("ZT_DASHBOARD_USERS must contain at least one role and PBKDF2 password hash.")


def create_token(username: str, role: DashboardRole) -> dict:
    now = int(time.time())
    payload = {
        "sub": username,
        "role": role.value,
        "iat": now,
        "exp": now + settings.auth_token_ttl_minutes * 60,
        "jti": secrets.token_urlsafe(16),
    }
    encoded = _b64(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())
    validate_auth_configuration()
    signature = hmac.new(settings.auth_signing_secret.encode(), encoded.encode(), hashlib.sha256).digest()
    return {"access_token": encoded + "." + _b64(signature), "token_type": "bearer", "expires_in": settings.auth_token_ttl_minutes * 60}


def login(username: str, password: str, client_ip: str = "unknown") -> dict:
    client_key = hmac.new(
        settings.auth_signing_secret.encode("utf-8"),
        ("dashboard-login:" + (client_ip or "unknown")).encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    now = time.time()
    conn = get_connection()
    try:
        # A DB transaction makes the throttle shared by all app workers.
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "DELETE FROM auth_login_attempts WHERE attempted_at <= ?",
            (now - settings.auth_failed_login_lock_seconds,),
        )
        count = conn.execute(
            "SELECT COUNT(*) FROM auth_login_attempts WHERE client_key = ? AND attempted_at > ?",
            (client_key, now - settings.auth_failed_login_lock_seconds),
        ).fetchone()[0]
        if count >= settings.auth_failed_login_threshold:
            conn.commit()
            raise HTTPException(status_code=429, detail="Too many failed login attempts. Try again later.")
        conn.execute(
            "INSERT INTO auth_login_attempts (client_key, attempted_at) VALUES (?, ?)",
            (client_key, now),
        )
        conn.commit()
    finally:
        conn.close()

    user = _configured_users().get(username)
    if not user:
        verify_password(password, _DUMMY_PASSWORD_HASH)
        ok = False
        role = DashboardRole.VIEWER
    else:
        role, encoded_hash = user
        ok = verify_password(password, encoded_hash)
    if not ok:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    conn = get_connection()
    try:
        conn.execute("DELETE FROM auth_login_attempts WHERE client_key = ?", (client_key,))
        conn.commit()
    finally:
        conn.close()
    return create_token(username, role)


def revoke_token(token: str) -> None:
    try:
        payload = decode_token(token)
        conn = get_connection()
        try:
            conn.execute(
                "INSERT OR IGNORE INTO revoked_dashboard_tokens (jti, expires_at) VALUES (?, ?)",
                (payload["jti"], int(payload["exp"])),
            )
            conn.commit()
        finally:
            conn.close()
    except HTTPException:
        return


def decode_token(token: str) -> dict:
    try:
        encoded, signature_text = token.rsplit(".", 1)
        expected = hmac.new(settings.auth_signing_secret.encode(), encoded.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _unb64(signature_text)):
            raise ValueError
        payload = json.loads(_unb64(encoded).decode("utf-8"))
        if int(payload["exp"]) <= int(time.time()):
            raise HTTPException(status_code=401, detail="Session has expired")
        if not isinstance(payload.get("jti"), str):
            raise ValueError
        conn = get_connection()
        try:
            revoked = conn.execute(
                "SELECT 1 FROM revoked_dashboard_tokens WHERE jti = ? AND expires_at > ?",
                (payload["jti"], int(time.time())),
            ).fetchone()
        finally:
            conn.close()
        if revoked:
            raise HTTPException(status_code=401, detail="Session has been revoked")
        if payload.get("role") not in {r.value for r in DashboardRole}:
            raise ValueError
        return payload
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or missing authentication token")


def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> dict:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    return decode_token(credentials.credentials)


def require_roles(*roles: DashboardRole):
    allowed = {role.value for role in roles}

    def dependency(user: dict = Depends(get_current_user)) -> dict:
        if user.get("role") not in allowed:
            raise HTTPException(status_code=403, detail="Insufficient role permissions")
        return user

    return dependency


_DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))

