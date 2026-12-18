from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from app.database.db import get_db
from app.models.base_models import Exam, Student, ExamRegistration, TemplateVersion, OmrTemplate, GeneratedSheet, AuditLog, User
from app.core.security import require_app_token, require_roles
from app.core.config import settings
from app.services.omr_pdf import build_sheet_pdf, build_two_up_sheet_pdf

from datetime import datetime, timezone
from pathlib import Path
import uuid, json, base64

router = APIRouter(prefix="/api/generate", tags=["generate"])


def _audit(db, actor_id, action, entity_type, entity_id, details):
    db.add(AuditLog(id=str(uuid.uuid4()), actor_user_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details_json=json.dumps(details), created_at=datetime.now(timezone.utc)))


def _sheet_to_dict(s: GeneratedSheet):
    return {"id": s.id, "exam_id": s.exam_id, "student_id": s.student_id, "template_version_id": s.template_version_id, "sheet_code": s.sheet_code, "pdf_path": s.pdf_path, "sheet_group_id": s.sheet_group_id, "sheet_slot": s.sheet_slot, "sheets_per_page": s.sheets_per_page, "status": s.status, "created_at": s.created_at.isoformat()}



def _template_version_payload(ver: TemplateVersion) -> dict:
    return {
        "version_number": ver.version_number,
        "total_questions": ver.total_questions,
        "options_per_question": ver.options_per_question,
        "columns_count": ver.columns_count,
        "bubble_radius_mm": ver.bubble_radius_mm,
        "layout_json": json.loads(ver.layout_json) if ver.layout_json else {},
    }


@router.get("/sheets")
def list_generated_sheets(exam_id: str | None = None, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    q = db.query(GeneratedSheet)
    if exam_id:
        q = q.filter(GeneratedSheet.exam_id == exam_id)
    rows = q.order_by(GeneratedSheet.created_at.desc()).limit(500).all()
    return [_sheet_to_dict(r) for r in rows]


@router.post("/sheets")
def generate_sheets(payload: dict = Body(...), db: Session = Depends(get_db), actor: User = Depends(require_roles("admin","operator")), __: None = Depends(require_app_token)):
    exam_id = payload.get("exam_id")
    template_version_id = payload.get("template_version_id")
    student_ids = payload.get("student_ids") or []
    if not exam_id or not template_version_id:
        raise HTTPException(status_code=400, detail="exam_id and template_version_id are required")
    exam = db.get(Exam, exam_id)
    if not exam or exam.is_deleted:
        raise HTTPException(status_code=404, detail="Exam not found")
    ver = db.get(TemplateVersion, template_version_id)
    if not ver:
        raise HTTPException(status_code=404, detail="Template version not found")
    tpl = db.get(OmrTemplate, ver.template_id)
    if not tpl or tpl.exam_id != exam_id:
        raise HTTPException(status_code=400, detail="Template version does not belong to exam")
    if not ver.is_locked:
        raise HTTPException(status_code=400, detail="Template version must be published/locked before generating sheets")

    if student_ids:
        students = db.query(Student).filter(Student.id.in_(student_ids)).all()
    else:
        reg_rows = db.query(ExamRegistration).filter(ExamRegistration.exam_id == exam_id).all()
        ids = [r.student_id for r in reg_rows]
        students = db.query(Student).filter(Student.id.in_(ids)).all() if ids else []
    if not students:
        raise HTTPException(status_code=400, detail="No students selected/registered for generation")

    out_dir = settings.resolved_data_dir / "Exams" / exam.code / "Generated"
    out_dir.mkdir(parents=True, exist_ok=True)
    created = []
    two_up = int(ver.total_questions) <= 50
    groups = [students[i:i + 2] for i in range(0, len(students), 2)] if two_up else [[s] for s in students]
    exam_payload = {"name": exam.name, "code": exam.code, "academic_year": exam.academic_year, "exam_date": exam.exam_date}
    template_payload = _template_version_payload(ver)
    for group in groups:
        codes = [uuid.uuid4().hex for _ in group]
        sheet_group_id = str(uuid.uuid4()) if two_up else None
        if two_up:
            filename = f"{group[0].registration_number}_{codes[0][:8]}_2up.pdf".replace("/", "_").replace("\\", "_")
            out_path = out_dir / filename
            entries = []
            for student, sheet_code in zip(group, codes):
                entries.append({
                    "student": {"name": student.name, "hall_ticket_number": student.hall_ticket_number, "registration_number": student.registration_number, "class_name": student.class_name, "group_name": student.group_name, "institution_name": student.institution_name},
                    "sheet_code": sheet_code,
                })
            meta = build_two_up_sheet_pdf(out_path=out_path, exam=exam_payload, entries=entries, template_version=template_payload)
        else:
            student = group[0]
            sheet_code = codes[0]
            filename = f"{student.registration_number}_{sheet_code[:8]}.pdf".replace("/", "_").replace("\\", "_")
            out_path = out_dir / filename
            meta = build_sheet_pdf(
                out_path=out_path,
                exam=exam_payload,
                student={"name": student.name, "hall_ticket_number": student.hall_ticket_number, "registration_number": student.registration_number, "class_name": student.class_name, "group_name": student.group_name, "institution_name": student.institution_name},
                template_version=template_payload,
                sheet_code=sheet_code,
            )
        for index, (student, sheet_code) in enumerate(zip(group, codes), start=1):
            rec = GeneratedSheet(id=str(uuid.uuid4()), exam_id=exam_id, student_id=student.id, template_version_id=ver.id, sheet_code=sheet_code, pdf_path=str(out_path), sheet_group_id=sheet_group_id, sheet_slot=index if two_up else 1, sheets_per_page=2 if two_up else 1, status="generated", created_at=datetime.now(timezone.utc))
            db.add(rec)
            slot_meta = meta["slots"][index - 1] if two_up else None
            created.append({"sheet_id": rec.id, "student_id": student.id, "registration_number": student.registration_number, "sheet_code": sheet_code, "pdf_path": str(out_path), "positions_count": slot_meta["positions_count"] if slot_meta else meta["positions_count"], "pages_count": meta.get("pages_count", 1), "sheet_slot": rec.sheet_slot, "sheets_per_page": rec.sheets_per_page})
    _audit(db, actor.id, "generate_sheets", "exam", exam_id, {"count": len(created), "template_version_id": template_version_id, "two_up": two_up})

    db.commit()
    return {"status": "ok", "count": len(created), "sheets": created}


@router.post("/calibration")
def generate_calibration_sheet(payload: dict = Body(...), db: Session = Depends(get_db), actor: User = Depends(require_roles("admin","operator")), __: None = Depends(require_app_token)):
    exam_id = payload.get("exam_id")
    template_version_id = payload.get("template_version_id")
    if not exam_id or not template_version_id:
        raise HTTPException(status_code=400, detail="exam_id and template_version_id are required")
    exam = db.get(Exam, exam_id)
    if not exam or exam.is_deleted:
        raise HTTPException(status_code=404, detail="Exam not found")
    ver = db.get(TemplateVersion, template_version_id)
    if not ver:
        raise HTTPException(status_code=404, detail="Template version not found")
    tpl = db.get(OmrTemplate, ver.template_id)
    if not tpl or tpl.exam_id != exam_id:
        raise HTTPException(status_code=400, detail="Template version does not belong to exam")
    sheet_code = f"CAL-{uuid.uuid4().hex[:12].upper()}"
    out_dir = settings.resolved_data_dir / "Exams" / exam.code / "Templates"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"calibration_v{ver.version_number}_{sheet_code}.pdf"
    build_sheet_pdf(
        out_path=out_path,
        exam={"name": exam.name, "code": exam.code, "academic_year": exam.academic_year, "exam_date": exam.exam_date},
        student={"name": "CALIBRATION SAMPLE", "hall_ticket_number": "CALIBRATION", "registration_number": "CALIBRATION", "class_name": "", "group_name": "", "institution_name": ""},
        template_version=_template_version_payload(ver),
        sheet_code=sheet_code,
        calibration=True,
    )
    _audit(db, actor.id, "generate_calibration_sheet", "template_version", ver.id, {"path": str(out_path)})
    db.commit()
    return {"status": "ok", "sheet_code": sheet_code, "pdf_path": str(out_path)}


@router.get("/sheets/{sheet_id}/file-base64")
def get_sheet_file_base64(sheet_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    s = db.get(GeneratedSheet, sheet_id)
    if not s:
        raise HTTPException(status_code=404, detail="Sheet not found")
    p = Path(s.pdf_path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="PDF file missing on disk")
    return {"filename": p.name, "content_base64": base64.b64encode(p.read_bytes()).decode("ascii")}


@router.get("/calibration/file-base64")
def get_calibration_file_base64(path: str, _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    p = Path(path)
    data_dir = settings.resolved_data_dir.resolve()
    try:
        rp = p.resolve()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid path")
    if data_dir not in rp.parents and rp != data_dir:
        raise HTTPException(status_code=403, detail="Access denied")
    if not rp.exists() or rp.suffix.lower() != ".pdf" or "Templates" not in rp.parts:
        raise HTTPException(status_code=404, detail="File not found")
    return {"filename": rp.name, "content_base64": base64.b64encode(rp.read_bytes()).decode("ascii")}
