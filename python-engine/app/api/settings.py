from fastapi import APIRouter, Depends, HTTPException, Body
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pathlib import Path
import json, uuid, base64
from datetime import datetime, timezone

from app.database.db import get_db
from app.models.base_models import AuditLog, User
from app.core.security import require_app_token, require_roles
from app.schemas.settings import InstitutionProfile, BrandingSettings, PrintSettings, AppPreferences
from app.services.settings_service import get_or_create_settings, settings_to_dict, apply_profile, apply_branding, apply_print, apply_preferences, save_logo, delete_logo_file

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _audit(db, actor_id, action, entity_id, details):
    db.add(AuditLog(id=str(uuid.uuid4()), actor_user_id=actor_id, action=action, entity_type="institution_settings", entity_id=entity_id, details_json=json.dumps(details), created_at=datetime.now(timezone.utc)))


@router.get("/institution")
def get_institution(db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    row = get_or_create_settings(db)
    return settings_to_dict(row)


@router.put("/institution")
def put_institution(payload: InstitutionProfile, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin")), __: None = Depends(require_app_token)):
    row = get_or_create_settings(db)
    apply_profile(row, payload, actor.id)
    _audit(db, actor.id, "update_institution_profile", row.id, {"fields": list(payload.model_dump().keys())})
    db.commit(); db.refresh(row)
    return settings_to_dict(row)


@router.get("/branding")
def get_branding(db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    return settings_to_dict(get_or_create_settings(db))


@router.put("/branding")
def put_branding(payload: BrandingSettings, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin")), __: None = Depends(require_app_token)):
    row = get_or_create_settings(db)
    apply_branding(row, payload, actor.id)
    _audit(db, actor.id, "update_branding_settings", row.id, payload.model_dump())
    db.commit(); db.refresh(row)
    return settings_to_dict(row)


@router.get("/print")
def get_print(db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    return settings_to_dict(get_or_create_settings(db))


@router.put("/print")
def put_print(payload: PrintSettings, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin")), __: None = Depends(require_app_token)):
    row = get_or_create_settings(db)
    try:
        apply_print(row, payload, actor.id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    _audit(db, actor.id, "update_print_settings", row.id, payload.model_dump())
    db.commit(); db.refresh(row)
    return settings_to_dict(row)


@router.get("/preferences")
def get_preferences(db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    return settings_to_dict(get_or_create_settings(db))


@router.put("/preferences")
def put_preferences(payload: AppPreferences, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin")), __: None = Depends(require_app_token)):
    row = get_or_create_settings(db)
    apply_preferences(row, payload, actor.id)
    _audit(db, actor.id, "update_preferences", row.id, payload.model_dump())
    db.commit(); db.refresh(row)
    return settings_to_dict(row)


@router.post("/institution/logo")
def upload_logo(payload: dict = Body(...), db: Session = Depends(get_db), actor: User = Depends(require_roles("admin")), __: None = Depends(require_app_token)):
    row = get_or_create_settings(db)
    try:
        result = save_logo(row, filename=str(payload.get("filename") or "logo"), content_base64=str(payload.get("content_base64") or ""), mime_type=str(payload.get("mime_type") or ""), user_id=actor.id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    _audit(db, actor.id, "upload_institution_logo", row.id, {"filename": row.logo_original_name, "mime_type": row.logo_mime_type, "size": row.logo_size})
    db.commit(); db.refresh(row)
    delete_logo_file(result.get("old_path"))
    return settings_to_dict(row)


@router.delete("/institution/logo")
def remove_logo(db: Session = Depends(get_db), actor: User = Depends(require_roles("admin")), __: None = Depends(require_app_token)):
    row = get_or_create_settings(db)
    old = row.logo_path
    row.logo_path = ""; row.logo_original_name = ""; row.logo_mime_type = ""; row.logo_size = 0
    row.updated_at = datetime.now(timezone.utc); row.updated_by = actor.id
    _audit(db, actor.id, "remove_institution_logo", row.id, {"had_logo": bool(old)})
    db.commit(); db.refresh(row)
    delete_logo_file(old)
    return settings_to_dict(row)


@router.get("/institution/logo")
def get_logo(db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    row = get_or_create_settings(db)
    if not row.logo_path:
        raise HTTPException(status_code=404, detail="No logo configured")
    p = Path(row.logo_path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Logo file missing")
    return FileResponse(str(p), media_type=row.logo_mime_type or "application/octet-stream", filename=row.logo_original_name or p.name)


@router.get("/institution/logo-base64")
def get_logo_base64(db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    row = get_or_create_settings(db)
    if not row.logo_path:
        return {"has_logo": False}
    p = Path(row.logo_path)
    if not p.exists():
        return {"has_logo": False, "missing": True}
    return {"has_logo": True, "mime_type": row.logo_mime_type or "application/octet-stream", "filename": row.logo_original_name or p.name, "content_base64": base64.b64encode(p.read_bytes()).decode("ascii")}
