from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Body
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.database.db import get_db
from app.models.base_models import Student, Exam, ExamRegistration, AuditLog, User
from app.schemas.student import StudentCreate, StudentUpdate, StudentOut, StudentImportResult, StudentImportError
from app.core.security import require_app_token, require_roles
from datetime import datetime, timezone
from io import BytesIO
import uuid, json, base64
from openpyxl import Workbook, load_workbook

router = APIRouter(prefix="/api/students", tags=["students"])


def _audit(db, actor_id, action, entity_id, details):
    db.add(AuditLog(id=str(uuid.uuid4()), actor_user_id=actor_id, action=action, entity_type="student", entity_id=entity_id, details_json=json.dumps(details), created_at=datetime.now(timezone.utc)))


@router.get("", response_model=list[StudentOut])
def list_students(q: str | None = None, db: Session = Depends(get_db), _: User = Depends(require_roles("admin", "operator", "viewer")), __: None = Depends(require_app_token)):
    query = db.query(Student)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Student.name.ilike(like), Student.registration_number.ilike(like), Student.hall_ticket_number.ilike(like)))
    return query.order_by(Student.created_at.desc()).limit(500).all()


@router.post("", response_model=StudentOut, status_code=201)
def create_student(payload: StudentCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin", "operator")), __: None = Depends(require_app_token)):
    if db.query(Student).filter(Student.registration_number == payload.registration_number).first():
        raise HTTPException(status_code=409, detail="Registration number already exists")
    if db.query(Student).filter(Student.hall_ticket_number == payload.hall_ticket_number).first():
        raise HTTPException(status_code=409, detail="Hall ticket number already exists")
    s = Student(id=str(uuid.uuid4()), created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc), **payload.model_dump())
    db.add(s)
    _audit(db, actor.id, "create_student", s.id, {"registration_number": s.registration_number})
    db.commit(); db.refresh(s)
    return s


@router.put("/{student_id}", response_model=StudentOut)
def update_student(student_id: str, payload: StudentUpdate, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin", "operator")), __: None = Depends(require_app_token)):
    s = db.get(Student, student_id)
    if not s:
        raise HTTPException(status_code=404, detail="Student not found")
    dup_reg = db.query(Student).filter(Student.registration_number == payload.registration_number, Student.id != student_id).first()
    dup_hall = db.query(Student).filter(Student.hall_ticket_number == payload.hall_ticket_number, Student.id != student_id).first()
    if dup_reg:
        raise HTTPException(status_code=409, detail="Registration number already exists")
    if dup_hall:
        raise HTTPException(status_code=409, detail="Hall ticket number already exists")
    for k, v in payload.model_dump().items():
        setattr(s, k, v)
    s.updated_at = datetime.now(timezone.utc)
    _audit(db, actor.id, "update_student", s.id, {"registration_number": s.registration_number})
    db.commit(); db.refresh(s)
    return s


@router.delete("/{student_id}")
def delete_student(student_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin")), __: None = Depends(require_app_token)):
    s = db.get(Student, student_id)
    if not s:
        raise HTTPException(status_code=404, detail="Student not found")
    db.delete(s)
    _audit(db, actor.id, "delete_student", s.id, {"registration_number": s.registration_number})
    db.commit()
    return {"status": "ok"}


def _students_workbook_bytes(db: Session) -> bytes:
    wb = Workbook(); ws = wb.active; ws.title = "Students"
    headers = ["registration_number","hall_ticket_number","name","class_name","group_name","institution_name","mobile_number","email","is_active"]
    ws.append(headers)
    for s in db.query(Student).order_by(Student.name.asc()).all():
        ws.append([s.registration_number,s.hall_ticket_number,s.name,s.class_name,s.group_name,s.institution_name,s.mobile_number,s.email,s.is_active])
    bio = BytesIO(); wb.save(bio); return bio.getvalue()


@router.get("/export.xlsx")
def export_students(db: Session = Depends(get_db), _: User = Depends(require_roles("admin", "operator", "viewer")), __: None = Depends(require_app_token)):
    bio = BytesIO(_students_workbook_bytes(db))
    return StreamingResponse(bio, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition":"attachment; filename=students.xlsx"})


@router.get("/export-base64")
def export_students_base64(db: Session = Depends(get_db), _: User = Depends(require_roles("admin", "operator", "viewer")), __: None = Depends(require_app_token)):
    return {"filename": "students.xlsx", "content_base64": base64.b64encode(_students_workbook_bytes(db)).decode("ascii")}


def _import_students_from_bytes(content: bytes, db: Session, actor: User, dry_run: bool = False) -> StudentImportResult:
    wb = load_workbook(BytesIO(content))
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise HTTPException(status_code=400, detail="Excel file is empty")
    header = [str(h).strip().lower() if h else "" for h in rows[0]]
    required = ["registration_number","hall_ticket_number","name"]
    missing = [c for c in required if c not in header]
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {', '.join(missing)}")
    idx = {name:i for i,name in enumerate(header)}
    result = StudentImportResult(total_rows=max(0,len(rows)-1), valid=0, imported=0, duplicates=0, invalid=0, errors=[])
    seen_reg=set(); seen_hall=set()
    for row_num, row in enumerate(rows[1:], start=2):
        data = {k: (row[i] if i < len(row) else None) for k,i in idx.items()}
        payload = {k: (str(data.get(k)).strip() if data.get(k) is not None else "") for k in ["registration_number","hall_ticket_number","name","class_name","group_name","institution_name","mobile_number","email"]}
        payload["is_active"] = str(data.get("is_active", True)).strip().lower() not in {"false","0","no"}
        errs = []
        for col in required:
            if not payload.get(col):
                errs.append(f"{col} is required")
        reg = payload["registration_number"]; hall = payload["hall_ticket_number"]
        if reg and (reg in seen_reg or db.query(Student).filter(Student.registration_number==reg).first()):
            errs.append("duplicate registration_number")
        if hall and (hall in seen_hall or db.query(Student).filter(Student.hall_ticket_number==hall).first()):
            errs.append("duplicate hall_ticket_number")
        if errs:
            result.invalid += 1
            if any("duplicate" in e for e in errs): result.duplicates += 1
            result.errors.append(StudentImportError(row=row_num, message="; ".join(errs), data={k: payload.get(k) for k in ["registration_number","hall_ticket_number","name"]}))
            continue
        result.valid += 1
        if not dry_run:
            s = Student(id=str(uuid.uuid4()), created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc), **payload)
            db.add(s)
            result.imported += 1
        seen_reg.add(reg); seen_hall.add(hall)
    if not dry_run and result.imported:
        _audit(db, actor.id, "import_students", None, {"imported": result.imported, "invalid": result.invalid})
        db.commit()
    return result


@router.post("/import", response_model=StudentImportResult)
async def import_students(file: UploadFile = File(...), dry_run: bool = False, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin", "operator")), __: None = Depends(require_app_token)):
    if not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Only .xlsx files are supported")
    content = await file.read()
    return _import_students_from_bytes(content, db, actor, dry_run=dry_run)


@router.post("/import-base64", response_model=StudentImportResult)
def import_students_base64(payload: dict = Body(...), dry_run: bool = False, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin", "operator")), __: None = Depends(require_app_token)):
    name = str(payload.get("filename", "upload.xlsx")).lower()
    if not name.endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Only .xlsx files are supported")
    b64 = payload.get("content_base64")
    if not b64:
        raise HTTPException(status_code=400, detail="Missing file content")
    try:
        content = base64.b64decode(b64)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid file content")
    return _import_students_from_bytes(content, db, actor, dry_run=dry_run)


@router.post("/{exam_id}/register/{student_id}")
def register_student_for_exam(exam_id: str, student_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin","operator")), __: None = Depends(require_app_token)):
    exam = db.get(Exam, exam_id); student = db.get(Student, student_id)
    if not exam or exam.is_deleted: raise HTTPException(status_code=404, detail="Exam not found")
    if not student: raise HTTPException(status_code=404, detail="Student not found")
    existing = db.query(ExamRegistration).filter(ExamRegistration.exam_id==exam_id, ExamRegistration.student_id==student_id).first()
    if existing: return {"status":"ok","registration_id": existing.id, "already_registered": True}
    reg = ExamRegistration(id=str(uuid.uuid4()), exam_id=exam_id, student_id=student_id, status="registered", created_at=datetime.now(timezone.utc))
    db.add(reg)
    _audit(db, actor.id, "register_student", reg.id, {"exam_id": exam_id, "student_id": student_id})
    db.commit()
    return {"status":"ok","registration_id": reg.id, "already_registered": False}
