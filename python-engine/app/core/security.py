from datetime import datetime, timedelta, timezone
import secrets
from typing import Any
from fastapi import Depends, Header, HTTPException, status
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from app.core.config import settings
from app.database.db import get_db
from app.models.base_models import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
# In-memory session store for Phase 2 foundation (single local backend process).
_SESSIONS: dict[str, dict[str, Any]] = {}
SESSION_TTL_HOURS = 12


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def create_session(user_id: str) -> str:
    token = secrets.token_urlsafe(32)
    _SESSIONS[token] = {"user_id": user_id, "exp": datetime.now(timezone.utc) + timedelta(hours=SESSION_TTL_HOURS)}
    return token


def revoke_session(token: str) -> None:
    _SESSIONS.pop(token, None)


def _get_token(authorization: str | None, x_session_token: str | None) -> str | None:
    if x_session_token:
        return x_session_token
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    return None


async def require_app_token(x_app_token: str | None = Header(default=None, alias="X-App-Token")) -> None:
    # In dev mode without a token configured, allow local access to ease bootstrap.
    if settings.env != "production" and not settings.app_token:
        return
    if not settings.app_token or x_app_token != settings.app_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized app token")


def get_current_user(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
    x_session_token: str | None = Header(default=None, alias="X-Session-Token"),
) -> User:
    token = _get_token(authorization, x_session_token)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    sess = _SESSIONS.get(token)
    if not sess or sess["exp"] < datetime.now(timezone.utc):
        _SESSIONS.pop(token, None)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")
    user = db.get(User, sess["user_id"])
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive or not found")
    return user


def require_roles(*roles: str):
    def dep(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user
    return dep
