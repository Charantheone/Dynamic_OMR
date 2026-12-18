from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from app.database.db import get_db
from app.models.base_models import ScanPageResponse, ScanPage, AuditLog, EvaluationResult, User
from app.core.security import require_app_token, require_roles
from app.services.scoring import score_scan_page
from datetime import datetime, timezone
import uuid, json

router = APIRouter(prefix="/api/scans", tags=["scan-review"])


@router.patch("/responses/{response_id}")
def patch_response(response_id: str, payload: dict = Body(...), db: Session = Depends(get_db), actor: User = Depends(require_roles("admin","operator")), __: None = Depends(require_app_token)):
    r = db.get(ScanPageResponse, response_id)
    if not r:
        raise HTTPException(status_code=404, detail="Response not found")
    if "selected_option" in payload:
        val = str(payload.get("selected_option") or "").strip().upper()[:1]
        r.selected_option = val or None
        if val:
            r.is_blank = False
    if "is_blank" in payload:
        r.is_blank = bool(payload.get("is_blank"))
        if r.is_blank:
            r.selected_option = None
    if "is_multiple" in payload:
        r.is_multiple = bool(payload.get("is_multiple"))
    if "confidence" in payload:
        r.confidence = float(payload.get("confidence", r.confidence))
    db.flush()
    latest_result = db.query(EvaluationResult).filter(EvaluationResult.scan_page_id == r.scan_page_id).order_by(EvaluationResult.created_at.desc()).first()
    rescore = None
    if latest_result:
        rescore = score_scan_page(db, r.scan_page_id, latest_result.answer_key_id)
    db.add(AuditLog(id=str(uuid.uuid4()), actor_user_id=actor.id, action="manual_review_response", entity_type="scan_page_response", entity_id=r.id, details_json=json.dumps({"payload": payload, "rescore": rescore}), created_at=datetime.now(timezone.utc)))
    db.commit()
    response = {"id":r.id,"selected_option":r.selected_option,"is_blank":r.is_blank,"is_multiple":r.is_multiple,"confidence":r.confidence}
    if rescore:
        response["rescore"] = rescore
    return response


@router.get("/pages/{page_id}/responses-full")
def page_responses_full(page_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    rows = db.query(ScanPageResponse).filter(ScanPageResponse.scan_page_id == page_id).order_by(ScanPageResponse.question_number.asc()).all()
    return [{"id":r.id,"question_number":r.question_number,"selected_option":r.selected_option,"confidence":r.confidence,"is_multiple":r.is_multiple,"is_blank":r.is_blank} for r in rows]
