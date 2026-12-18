from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from app.database.db import get_db
from app.models.base_models import OmrTemplate, TemplateVersion, Exam, AuditLog, User
from app.schemas.template import TemplateCreate, TemplateOut, TemplateVersionOut, TemplateVersionCreate
from app.core.security import require_app_token, require_roles
from app.services.template_geometry import validate_layout, compute_layout
from datetime import datetime, timezone
import uuid, json

router = APIRouter(prefix="/api/templates", tags=["templates"])


def _audit(db, actor_id, action, entity_type, entity_id, details):
    db.add(AuditLog(id=str(uuid.uuid4()), actor_user_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details_json=json.dumps(details), created_at=datetime.now(timezone.utc)))


def _validate_layout(v: TemplateVersionCreate):
    if v.columns_count not in (1, 2, 3, 4):
        raise HTTPException(status_code=400, detail="columns_count must be 1, 2, 3, or 4")
    if v.page_size != "A4" or v.orientation != "portrait":
        raise HTTPException(status_code=400, detail="Only A4 portrait is supported in this phase")
    payload = v.model_dump()
    lj = dict(payload.get("layout_json") or {})
    lj.setdefault("layout_mode", payload.get("layout_mode", "standard"))
    if payload.get("questions_per_page"):
        lj.setdefault("questions_per_page", payload["questions_per_page"])
    payload["layout_json"] = lj
    try:
        return validate_layout(payload)
    except ValueError as e:
        # include suggestions when possible
        try:
            layout = compute_layout(payload, allow_multi_page=True)
            raise HTTPException(status_code=400, detail={"message": str(e), "metrics": layout.get("metrics"), "suggestions": layout.get("suggestions", [])})
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(status_code=400, detail=str(e))


@router.post("/validate-layout")
def validate_layout_endpoint(payload: TemplateVersionCreate = Body(...), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    layout = _validate_layout(payload)
    return {"ok": True, "metrics": layout.get("metrics"), "layout_mode": layout.get("layout_mode"), "pages": layout.get("pages"), "suggestions": layout.get("suggestions", []), "layout": layout}


@router.get("", response_model=list[TemplateOut])
def list_templates(exam_id: str | None = None, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    q = db.query(OmrTemplate).filter(OmrTemplate.is_active == True)  # noqa: E712
    if exam_id:
        q = q.filter(OmrTemplate.exam_id == exam_id)
    return q.order_by(OmrTemplate.created_at.desc()).all()


@router.post("", response_model=TemplateOut, status_code=201)
def create_template(payload: TemplateCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin","operator")), __: None = Depends(require_app_token)):
    exam = db.get(Exam, payload.exam_id)
    if not exam or exam.is_deleted:
        raise HTTPException(status_code=404, detail="Exam not found")
    layout = _validate_layout(payload.version)
    tpl = OmrTemplate(id=str(uuid.uuid4()), exam_id=payload.exam_id, name=payload.name.strip(), description=payload.description, is_active=True, created_by=actor.id, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc))
    db.add(tpl)
    ver = TemplateVersion(id=str(uuid.uuid4()), template_id=tpl.id, version_number=1, status="draft", page_size=payload.version.page_size, orientation=payload.version.orientation,
                          total_questions=payload.version.total_questions, options_per_question=payload.version.options_per_question, columns_count=payload.version.columns_count,
                          bubble_radius_mm=payload.version.bubble_radius_mm, layout_json=json.dumps(layout), is_locked=False, created_by=actor.id, created_at=datetime.now(timezone.utc))
    db.add(ver)
    _audit(db, actor.id, "create_template", "omr_template", tpl.id, {"exam_id": tpl.exam_id, "name": tpl.name, "layout_mode": layout.get("layout_mode")})
    db.commit(); db.refresh(tpl)
    return tpl


@router.get("/{template_id}", response_model=TemplateOut)
def get_template(template_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    tpl = db.get(OmrTemplate, template_id)
    if not tpl: raise HTTPException(status_code=404, detail="Template not found")
    return tpl


@router.get("/{template_id}/versions", response_model=list[TemplateVersionOut])
def list_versions(template_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    tpl = db.get(OmrTemplate, template_id)
    if not tpl: raise HTTPException(status_code=404, detail="Template not found")
    return db.query(TemplateVersion).filter(TemplateVersion.template_id == template_id).order_by(TemplateVersion.version_number.desc()).all()


@router.post("/{template_id}/versions", response_model=TemplateVersionOut, status_code=201)
def create_version(template_id: str, payload: TemplateVersionCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin","operator")), __: None = Depends(require_app_token)):
    tpl = db.get(OmrTemplate, template_id)
    if not tpl: raise HTTPException(status_code=404, detail="Template not found")
    layout = _validate_layout(payload)
    latest = db.query(TemplateVersion).filter(TemplateVersion.template_id == template_id).order_by(TemplateVersion.version_number.desc()).first()
    next_no = (latest.version_number + 1) if latest else 1
    ver = TemplateVersion(id=str(uuid.uuid4()), template_id=template_id, version_number=next_no, status="draft", page_size=payload.page_size, orientation=payload.orientation,
                          total_questions=payload.total_questions, options_per_question=payload.options_per_question, columns_count=payload.columns_count,
                          bubble_radius_mm=payload.bubble_radius_mm, layout_json=json.dumps(layout), is_locked=False, created_by=actor.id, created_at=datetime.now(timezone.utc))
    db.add(ver)
    _audit(db, actor.id, "create_template_version", "template_version", ver.id, {"template_id": template_id, "version": next_no, "layout_mode": layout.get("layout_mode")})
    db.commit(); db.refresh(ver)
    return ver


@router.post("/versions/{version_id}/publish", response_model=TemplateVersionOut)
def publish_version(version_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin","operator")), __: None = Depends(require_app_token)):
    ver = db.get(TemplateVersion, version_id)
    if not ver: raise HTTPException(status_code=404, detail="Template version not found")
    if ver.is_locked:
        return ver
    ver.status = "published"
    ver.is_locked = True
    _audit(db, actor.id, "publish_template_version", "template_version", ver.id, {"template_id": ver.template_id, "version": ver.version_number})
    db.commit(); db.refresh(ver)
    return ver
