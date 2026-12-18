from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from app.database.db import get_db
from app.models.base_models import User, AuditLog
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserOut
from app.core.security import hash_password, verify_password, create_session, revoke_session, get_current_user, require_roles, require_app_token
from datetime import datetime, timezone
import uuid
import json

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _audit(db: Session, actor_id: str | None, action: str, entity_type: str, entity_id: str | None, details: dict):
    db.add(AuditLog(id=str(uuid.uuid4()), actor_user_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details_json=json.dumps(details), created_at=datetime.now(timezone.utc)))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db), _: None = Depends(require_app_token)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_session(user.id)
    _audit(db, user.id, "login", "user", user.id, {"username": user.username})
    db.commit()
    return TokenResponse(access_token=token, user=user)


@router.post("/logout")
def logout(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    authorization: str | None = None,
    x_session_token: str | None = Header(default=None, alias="X-Session-Token"),
):
    token = x_session_token
    if not token and authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
    if token:
        revoke_session(token)
    _audit(db, user.id, "logout", "user", user.id, {})
    db.commit()
    return {"status": "ok"}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user), _: None = Depends(require_app_token)):
    return user


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: User = Depends(require_roles("admin")), __: None = Depends(require_app_token)):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(payload: UserCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin")), __: None = Depends(require_app_token)):
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=409, detail="Username already exists")
    user = User(id=str(uuid.uuid4()), username=payload.username.strip(), full_name=payload.full_name.strip(),
                password_hash=hash_password(payload.password), role=payload.role, is_active=payload.is_active,
                created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc))
    db.add(user)
    _audit(db, actor.id, "create_user", "user", user.id, {"username": user.username, "role": user.role})
    db.commit()
    db.refresh(user)
    return user
