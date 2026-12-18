from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.db import get_db
from app.models.base_models import Exam, AuditLog, User, ExamRegistration, Student
from app.schemas.exam import ExamCreate, ExamUpdate, ExamOut
from app.core.security import require_app_token, require_roles
from datetime import datetime, timezone
import uuid, json

router = APIRouter(prefix="/api/exams", tags=["exams"])


def _audit(db, actor_id, action, entity_id, details):
    db.add(AuditLog(id=str(uuid.uuid4()), actor_user_id=actor_id, action=action, entity_type="exam", entity_id=entity_id, details_json=json.dumps(details), created_at=datetime.now(timezone.utc)))


@router.get("", response_model=list[ExamOut])
def list_exams(db: Session = Depends(get_db), _: User = Depends(require_roles("admin", "operator", "viewer")), __: None = Depends(require_app_token)):
    return db.query(Exam).filter(Exam.is_deleted == False).order_by(Exam.created_at.desc()).all()  # noqa: E712


@router.post("", response_model=ExamOut, status_code=201)
def create_exam(payload: ExamCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin", "operator")), __: None = Depends(require_app_token)):
    if db.query(Exam).filter(Exam.code == payload.code).first():
        raise HTTPException(status_code=409, detail="Exam code already exists")
    exam = Exam(id=str(uuid.uuid4()), created_by=actor.id, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc), **payload.model_dump())
    db.add(exam)
    _audit(db, actor.id, "create_exam", exam.id, {"code": exam.code})
    db.commit(); db.refresh(exam)
    return exam


@router.get("/{exam_id}", response_model=ExamOut)
def get_exam(exam_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin", "operator", "viewer")), __: None = Depends(require_app_token)):
    exam = db.get(Exam, exam_id)
    if not exam or exam.is_deleted:
        raise HTTPException(status_code=404, detail="Exam not found")
    return exam


@router.put("/{exam_id}", response_model=ExamOut)
def update_exam(exam_id: str, payload: ExamUpdate, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin", "operator")), __: None = Depends(require_app_token)):
    exam = db.get(Exam, exam_id)
    if not exam or exam.is_deleted:
        raise HTTPException(status_code=404, detail="Exam not found")
    existing = db.query(Exam).filter(Exam.code == payload.code, Exam.id != exam_id).first()
    if existing:
        raise HTTPException(status_code=409, detail="Exam code already exists")
    for k, v in payload.model_dump().items():
        setattr(exam, k, v)
    exam.updated_at = datetime.now(timezone.utc)
    _audit(db, actor.id, "update_exam", exam.id, {"code": exam.code})
    db.commit(); db.refresh(exam)
    return exam


@router.delete("/{exam_id}")
def delete_exam(exam_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin")), __: None = Depends(require_app_token)):
    exam = db.get(Exam, exam_id)
    if not exam or exam.is_deleted:
        raise HTTPException(status_code=404, detail="Exam not found")
    exam.is_deleted = True
    exam.updated_at = datetime.now(timezone.utc)
    _audit(db, actor.id, "delete_exam", exam.id, {"code": exam.code})
    db.commit()
    return {"status": "ok"}


@router.get("/{exam_id}/registrations")
def list_exam_registrations(exam_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin", "operator", "viewer")), __: None = Depends(require_app_token)):
    exam = db.get(Exam, exam_id)
    if not exam or exam.is_deleted:
        raise HTTPException(status_code=404, detail="Exam not found")
    rows = (
        db.query(ExamRegistration, Student)
        .join(Student, Student.id == ExamRegistration.student_id)
        .filter(ExamRegistration.exam_id == exam_id)
        .order_by(Student.name.asc())
        .all()
    )
    return [{"registration_id": r.id, "status": r.status, "student_id": s.id, "registration_number": s.registration_number, "hall_ticket_number": s.hall_ticket_number, "name": s.name} for r, s in rows]
