from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone, timedelta
from typing import Optional

from app.database.db import get_db
from app.models.base_models import Exam, Student, GeneratedSheet, ScanBatch, ScanPage, EvaluationResult, AuditLog, User, ExamRegistration
from app.core.security import require_app_token, require_roles

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _parse_date(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    try:
        # accept YYYY-MM-DD
        return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _range(from_date: Optional[str], to_date: Optional[str]):
    start = _parse_date(from_date)
    end = _parse_date(to_date)
    if end:
        end = end + timedelta(days=1) - timedelta(microseconds=1)
    return start, end


@router.get("/summary")
def summary(from_date: Optional[str] = None, to_date: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    start, end = _range(from_date, to_date)
    def count(q):
        return int(q.scalar() or 0)

    total_exams = count(db.query(func.count(Exam.id)).filter(Exam.is_deleted == False))  # noqa: E712
    active_exams = count(db.query(func.count(Exam.id)).filter(Exam.is_deleted == False, Exam.status == "active"))  # noqa: E712
    total_students = count(db.query(func.count(Student.id)))
    generated = db.query(func.count(GeneratedSheet.id))
    scanned = db.query(func.count(ScanPage.id))
    evaluated = db.query(func.count(EvaluationResult.id))
    pending = db.query(func.count(ScanPage.id)).filter(ScanPage.status == "needs_review")
    failed = db.query(func.count(ScanPage.id)).filter(ScanPage.status.in_(["failed", "rejected"]))
    # date-filtered deltas (for cards that make sense)
    if start:
        gen_f = generated.filter(GeneratedSheet.created_at >= start)
        scan_f = scanned.filter(ScanPage.created_at >= start)
        eval_f = evaluated.filter(EvaluationResult.created_at >= start)
        if end:
            gen_f = gen_f.filter(GeneratedSheet.created_at <= end)
            scan_f = scan_f.filter(ScanPage.created_at <= end)
            eval_f = eval_f.filter(EvaluationResult.created_at <= end)
    else:
        gen_f = generated; scan_f = scanned; eval_f = evaluated

    return {
        "cards": {
            "total_examinations": {"value": total_exams, "lifetime": True},
            "active_examinations": {"value": active_exams, "lifetime": True},
            "registered_students": {"value": total_students, "lifetime": True},
            "generated_omr_sheets": {"value": count(generated), "filtered_value": count(gen_f), "lifetime": False},
            "scanned_sheets": {"value": count(scanned), "filtered_value": count(scan_f), "lifetime": False},
            "evaluated_sheets": {"value": count(evaluated), "filtered_value": count(eval_f), "lifetime": False},
            "pending_verification": {"value": count(pending), "lifetime": True},
            "failed_rejected": {"value": count(failed), "lifetime": True},
        },
        "filter": {"from_date": from_date, "to_date": to_date},
    }


@router.get("/examinations")
def recent_examinations(limit: int = 8, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    limit = max(1, min(limit, 50))
    rows = db.query(Exam).filter(Exam.is_deleted == False).order_by(Exam.created_at.desc()).limit(limit).all()  # noqa: E712
    out = []
    for e in rows:
        reg = int(db.query(func.count(ExamRegistration.id)).filter(ExamRegistration.exam_id == e.id).scalar() or 0)
        gen = int(db.query(func.count(GeneratedSheet.id)).filter(GeneratedSheet.exam_id == e.id).scalar() or 0)
        evald = int(db.query(func.count(EvaluationResult.id)).filter(EvaluationResult.exam_id == e.id).scalar() or 0)
        out.append({
            "id": e.id, "name": e.name, "code": e.code, "exam_date": e.exam_date, "status": e.status,
            "registered_students": reg, "generated_sheets": gen, "evaluated_sheets": evald,
            "evaluation_status": "completed" if evald > 0 and evald >= gen and gen > 0 else ("in_progress" if evald > 0 else "pending")
        })
    return out


@router.get("/activities")
def recent_activities(limit: int = 15, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    limit = max(1, min(limit, 100))
    rows = db.query(AuditLog, User).outerjoin(User, User.id == AuditLog.actor_user_id).order_by(AuditLog.created_at.desc()).limit(limit).all()
    label_map = {
        "create_exam": "Examination created",
        "import_students": "Students imported",
        "generate_sheets": "OMR sheets generated",
        "upload_scan_batch": "Scan batch imported",
        "score_scan_page": "Evaluation completed",
        "manual_review_response": "Manual verification completed",
        "create_backup": "Backup created",
        "restore_backup": "Backup restored",
        "update_institution_profile": "Institution profile updated",
        "upload_institution_logo": "Institution logo updated",
    }
    items = []
    for log, user in rows:
        items.append({
            "id": log.id,
            "action": log.action,
            "message": label_map.get(log.action, log.action.replace("_", " ").capitalize()),
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "created_at": log.created_at.isoformat(),
            "actor": user.full_name or user.username if user else None,
        })
    return items


@router.get("/processing-stats")
def processing_stats(from_date: Optional[str] = None, to_date: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    start, end = _range(from_date, to_date)
    def qcount(model, col=None):
        q = db.query(func.count(model.id))
        if start:
            q = q.filter((col or model.created_at) >= start)
        if end:
            q = q.filter((col or model.created_at) <= end)
        return int(q.scalar() or 0)
    generated = qcount(GeneratedSheet)
    scanned = qcount(ScanPage)
    evaluated = qcount(EvaluationResult)
    pending = int(db.query(func.count(ScanPage.id)).filter(ScanPage.status == "needs_review").scalar() or 0)
    failed = int(db.query(func.count(ScanPage.id)).filter(ScanPage.status.in_(["failed","rejected"])) .scalar() or 0)
    total = max(generated, 1)
    return {
        "generated": generated,
        "scanned": scanned,
        "evaluated": evaluated,
        "pending_verification": pending,
        "failed": failed,
        "completion_percent": round((evaluated / total) * 100, 1) if generated else 0.0,
    }
