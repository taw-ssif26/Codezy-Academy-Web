"""Password hashing, JWT tokens, and auth dependencies.

- Passwords: bcrypt (never stored or logged in plaintext).
- Tokens: short-lived JWT access tokens signed with SECRET_KEY.
- Every protected route resolves the current user server-side; roles are
  never trusted from the client.
"""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import ApiError

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 12  # 12h for this community platform


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        if len(password.encode("utf-8")) > 72:
            return False
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(subject: str, role: str, session_id: str) -> str:
    settings = get_settings()
    payload = {
        "sub": subject,
        "jti": session_id,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise ApiError(401, "token_expired", "Your session has expired. Please sign in again.")
    except jwt.InvalidTokenError:
        raise ApiError(401, "invalid_token", "Invalid session. Please sign in again.")


def _bearer_token(request: Request) -> str:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        raise ApiError(401, "unauthorized", "Sign in required.")
    return header[7:].strip()


def get_current_user(request: Request, db: Session = Depends(get_db)):
    """Resolve the authenticated user or raise 401. Imported lazily to avoid cycles."""
    from app.modules.users import User, AuthSession

    token = _bearer_token(request)
    payload = decode_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise ApiError(401, "invalid_token", "Invalid session. Please sign in again.")
    session_id = payload.get("jti")
    session = db.get(AuthSession, session_id) if isinstance(session_id, str) else None
    if session is None or session.user_id != user_id or session.revoked_at is not None:
        raise ApiError(401, "unauthorized", "Sign in required.")
    expiry = session.expires_at
    if expiry.tzinfo is None:  # SQLite returns naive UTC timestamps.
        expiry = expiry.replace(tzinfo=timezone.utc)
    if expiry <= datetime.now(timezone.utc):
        raise ApiError(401, "unauthorized", "Sign in required.")
    user = db.get(User, user_id)
    if user is None or not user.is_active or not user.email_verified:
        raise ApiError(401, "unauthorized", "Sign in required.")
    return user


def require_admin(request: Request, user=Depends(get_current_user), db: Session = Depends(get_db)):
    from app.modules.users import AuthSession, AdminMFA
    if user.role != "admin":
        raise ApiError(403, "forbidden", "Admin access required.")
    session_id = decode_token(_bearer_token(request)).get("jti")
    session = db.get(AuthSession, session_id)
    factor = db.get(AdminMFA, user.id)
    if not session or not session.mfa_verified or not factor or not factor.enabled:
        raise ApiError(403, "mfa_required", "Set up or verify administrator two-factor authentication.")
    return user
