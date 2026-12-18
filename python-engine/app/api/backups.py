from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from pathlib import Path
from datetime import datetime, timezone
import base64
import uuid
import json

from app.database.db import get_db, rebind_engine
from app.models.base_models import AuditLog, User
from app.core.security import require_app_token, require_roles
from app.core.config import settings
from app.services.backup import create_backup, list_backups, validate_backup, restore_backup

router = APIRouter(prefix="/api/backups", tags=["backups"])


def _audit(db, actor_id, action, entity_id, details):
    db.add(AuditLog(id=str(uuid.uuid4()), actor_user_id=actor_id, action=action, entity_type="backup", entity_id=entity_id, details_json=json.dumps(details), created_at=datetime.now(timezone.utc)))


@router.get("")
def list_backup_items(_: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    return list_backups()


@router.post("/create")
def create_backup_item(payload: dict = Body(default={}), db: Session = Depends(get_db), actor: User = Depends(require_roles("admin")), __: None = Depends(require_app_token)):
    try:
        result = create_backup(include_exams=bool(payload.get("include_exams", True)), include_config=bool(payload.get("include_config", True)), note=str(payload.get("note") or ""))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    _audit(db, actor.id, "create_backup", result["backup_name"], {"path": result["backup_path"], "size_bytes": result["size_bytes"]})
    db.commit()
    return result


@router.get("/file-base64")
def backup_file_base64(path: str, _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    p = Path(path)
    backups_dir = settings.resolved_data_dir / "Backups"
    try:
        resolved = p.resolve()
        backups_dir_resolved = backups_dir.resolve()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid path")
    if backups_dir_resolved not in resolved.parents and resolved != backups_dir_resolved:
        raise HTTPException(status_code=403, detail="Path not allowed")
    if not resolved.exists() or not resolved.is_file():
        raise HTTPException(status_code=404, detail="Backup file not found")
    return {"filename": resolved.name, "content_base64": base64.b64encode(resolved.read_bytes()).decode("ascii")}


@router.post("/validate")
def validate_backup_item(payload: dict = Body(...), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    path = str(payload.get("path") or "")
    if not path:
        raise HTTPException(status_code=400, detail="path is required")
    try:
        manifest = validate_backup(Path(path))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"status": "ok", "manifest": manifest}


@router.post("/restore")
def restore_backup_item(payload: dict = Body(...), db: Session = Depends(get_db), actor: User = Depends(require_roles("admin")), __: None = Depends(require_app_token)):
    path = str(payload.get("path") or "")
    if not path:
        raise HTTPException(status_code=400, detail="path is required")
    try:
        result = restore_backup(Path(path))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    _audit(db, actor.id, "restore_backup", Path(path).name, {"path": path, "pre_restore_backup": result.get("pre_restore_backup", {}).get("backup_name")})
    db.commit()
    rebind_engine()
    return result


@router.post("/restore-upload")
def restore_backup_upload(payload: dict = Body(...), db: Session = Depends(get_db), actor: User = Depends(require_roles("admin")), __: None = Depends(require_app_token)):
    b64 = payload.get("content_base64")
    filename = str(payload.get("filename") or "uploaded_backup.zip")
    if not b64:
        raise HTTPException(status_code=400, detail="content_base64 is required")
    if not filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Backup file must be a .zip")
    try:
        content = base64.b64decode(b64)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid backup content")
    temp_path = settings.resolved_data_dir / "Temp" / f"upload_{uuid.uuid4().hex}_{Path(filename).name}"
    temp_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path.write_bytes(content)
    try:
        result = restore_backup(temp_path)
    except ValueError as exc:
        temp_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc))
    _audit(db, actor.id, "restore_backup_upload", temp_path.name, {"source_name": filename, "pre_restore_backup": result.get("pre_restore_backup", {}).get("backup_name")})
    db.commit()
    rebind_engine()
    temp_path.unlink(missing_ok=True)
    return result
