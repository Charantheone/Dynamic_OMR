from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from app.database.db import get_db
from app.models.base_models import AnswerKey, AnswerKeyItem, Exam, ScanPage, ScanBatch, ScanPageResponse, EvaluationResult, User, AuditLog, GeneratedSheet, Student
from app.core.security import require_app_token, require_roles
from app.services.scoring import score_scan_page
from app.services.calibration import DEFAULT_THRESHOLDS, get_thresholds, save_thresholds
from app.services.layout import layout_for_page
from app.omr.processor import load_image, detect_bubbles
from pathlib import Path
from datetime import datetime, timezone
from io import BytesIO
import base64, uuid, json
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


def _audit(db, actor_id, action, entity_type, entity_id, details):
    db.add(AuditLog(id=str(uuid.uuid4()), actor_user_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details_json=json.dumps(details), created_at=datetime.now(timezone.utc)))


@router.get("/answer-keys")
def list_answer_keys(exam_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    rows = db.query(AnswerKey).filter(AnswerKey.exam_id == exam_id).order_by(AnswerKey.created_at.desc()).all()
    return [{"id":r.id,"exam_id":r.exam_id,"name":r.name,"template_version_id":r.template_version_id,"created_at":r.created_at.isoformat()} for r in rows]


@router.post("/answer-keys")
def create_answer_key(payload: dict = Body(...), db: Session = Depends(get_db), actor: User = Depends(require_roles("admin","operator")), __: None = Depends(require_app_token)):
    exam_id = payload.get("exam_id")
    name = (payload.get("name") or "Answer Key").strip()
    items = payload.get("items") or []
    if not exam_id or not db.get(Exam, exam_id):
        raise HTTPException(status_code=404, detail="Exam not found")
    if not isinstance(items, list) or not items:
        raise HTTPException(status_code=400, detail="Answer key items required")
    key = AnswerKey(id=str(uuid.uuid4()), exam_id=exam_id, template_version_id=payload.get("template_version_id"), name=name, created_by=actor.id, created_at=datetime.now(timezone.utc))
    db.add(key); db.flush()
    seen=set()
    for it in items:
        qn = int(it.get("question_number"))
        if qn in seen: 
            continue
        seen.add(qn)
        opt = str(it.get("correct_option","")).strip().upper()[:1]
        marks = float(it.get("marks", 1.0))
        if not opt:
            continue
        db.add(AnswerKeyItem(id=str(uuid.uuid4()), answer_key_id=key.id, question_number=qn, correct_option=opt, marks=marks))
    _audit(db, actor.id, "create_answer_key", "answer_key", key.id, {"exam_id": exam_id, "items": len(seen)})
    db.commit()
    return {"id": key.id}


@router.get("/answer-keys/{key_id}")
def get_answer_key(key_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    key = db.get(AnswerKey, key_id)
    if not key: raise HTTPException(status_code=404, detail="Answer key not found")
    items = db.query(AnswerKeyItem).filter(AnswerKeyItem.answer_key_id == key_id).order_by(AnswerKeyItem.question_number.asc()).all()
    return {"id":key.id,"exam_id":key.exam_id,"name":key.name,"items":[{"question_number":i.question_number,"correct_option":i.correct_option,"marks":i.marks} for i in items]}


@router.post("/score-page")
def score_page(payload: dict = Body(...), db: Session = Depends(get_db), actor: User = Depends(require_roles("admin","operator")), __: None = Depends(require_app_token)):
    try:
        result = score_scan_page(db, payload.get("scan_page_id"), payload.get("answer_key_id"))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    _audit(db, actor.id, "score_scan_page", "scan_page", result["scan_page_id"], {"score": result["score"], "max_score": result["max_score"], "answer_key_id": result["answer_key_id"]})
    db.commit()
    return result


@router.get("/results")
def list_results(exam_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    rows = db.query(EvaluationResult).filter(EvaluationResult.exam_id == exam_id).order_by(EvaluationResult.created_at.desc()).limit(500).all()
    return [{"id":r.id,"scan_page_id":r.scan_page_id,"exam_id":r.exam_id,"answer_key_id":r.answer_key_id,"total_questions":r.total_questions,"correct":r.correct_count,"wrong":r.wrong_count,"blank":r.blank_count,"multiple":r.multiple_count,"score":r.score,"max_score":r.max_score,"created_at":r.created_at.isoformat()} for r in rows]


def _results_rows(db: Session, exam_id: str):
    query = db.query(EvaluationResult, ScanPage, GeneratedSheet, Student).join(ScanPage, EvaluationResult.scan_page_id == ScanPage.id).outerjoin(GeneratedSheet, GeneratedSheet.sheet_code == ScanPage.sheet_code_detected).outerjoin(Student, GeneratedSheet.student_id == Student.id).filter(EvaluationResult.exam_id == exam_id)
    return query.order_by(EvaluationResult.created_at.desc()).all()


def _results_workbook_bytes(db: Session, exam_id: str) -> bytes:
    wb = Workbook(); ws = wb.active; ws.title = "Results"
    ws.append(["registration_number","hall_ticket_number","student_name","sheet_code","score","max_score","total_questions","correct","wrong","blank","multiple","evaluated_at"])
    for result, page, sheet, student in _results_rows(db, exam_id):
        ws.append([
            student.registration_number if student else "",
            student.hall_ticket_number if student else "",
            student.name if student else "",
            page.sheet_code_detected or "",
            result.score, result.max_score, result.total_questions,
            result.correct_count, result.wrong_count, result.blank_count, result.multiple_count,
            result.created_at.isoformat(),
        ])
    bio = BytesIO(); wb.save(bio); return bio.getvalue()


@router.get("/results/export-base64")
def export_results_base64(exam_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    data = _results_workbook_bytes(db, exam_id)
    return {"filename": f"results_{exam_id[:8]}.xlsx", "content_base64": base64.b64encode(data).decode("ascii")}


@router.get("/results/report-base64")
def results_report_base64(exam_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    rows = _results_rows(db, exam_id)
    bio = BytesIO()
    c = canvas.Canvas(bio, pagesize=A4)
    width, height = A4
    y = height - 45
    c.setFont("Helvetica-Bold", 14); c.drawString(40, y, f"OMR Results - {exam.name} ({exam.code})")
    y -= 25; c.setFont("Helvetica", 9)
    c.drawString(40, y, "Reg No | Name | Sheet Code | Score | Correct | Wrong | Blank | Multi")
    y -= 12
    for result, page, sheet, student in rows:
        if y < 50:
            c.showPage(); y = height - 45; c.setFont("Helvetica", 9)
        line = f"{(student.registration_number if student else '-')[:14]} | {(student.name if student else '-')[:20]} | {(page.sheet_code_detected or '-')[:12]} | {result.score:g}/{result.max_score:g} | {result.correct_count} | {result.wrong_count} | {result.blank_count} | {result.multiple_count}"
        c.drawString(40, y, line)
        y -= 11
    c.save()
    return {"filename": f"results_{exam.code}.pdf", "content_base64": base64.b64encode(bio.getvalue()).decode("ascii")}


def _percentage(result: EvaluationResult) -> float:
    max_score = float(result.max_score or 0)
    if max_score <= 0:
        return 0.0
    return round((float(result.score) / max_score) * 100, 2)


def _question_stats(db: Session, rows, key_id: str | None):
    if not key_id:
        return []
    items = db.query(AnswerKeyItem).filter(AnswerKeyItem.answer_key_id == key_id).order_by(AnswerKeyItem.question_number.asc()).all()
    if not items:
        return []
    page_ids = [page.id for _, page, _, _ in rows]
    if not page_ids:
        return []
    responses = db.query(ScanPageResponse).filter(ScanPageResponse.scan_page_id.in_(page_ids)).all()
    grouped = {}
    for response in responses:
        grouped.setdefault(response.question_number, []).append(response)
    stats = []
    for item in items:
        question_responses = grouped.get(item.question_number, [])
        total = len(rows)
        correct = sum(1 for r in question_responses if not r.is_blank and not r.is_multiple and (r.selected_option or "").upper() == item.correct_option.upper())
        blank = sum(1 for r in question_responses if r.is_blank or not r.selected_option)
        multiple = sum(1 for r in question_responses if r.is_multiple)
        confidence = sum(float(r.confidence or 0) for r in question_responses) / len(question_responses) if question_responses else 0.0
        accuracy = round((correct / total) * 100, 2) if total else 0.0
        blank_rate = round((blank / total) * 100, 2) if total else 0.0
        multiple_rate = round((multiple / total) * 100, 2) if total else 0.0
        stats.append({
            "question_number": item.question_number,
            "correct_option": item.correct_option,
            "correct": correct,
            "blank": blank,
            "multiple": multiple,
            "accuracy": accuracy,
            "blank_rate": blank_rate,
            "multiple_rate": multiple_rate,
            "average_confidence": round(confidence, 3),
            "needs_review": confidence < 0.35 or multiple_rate >= 20 or blank_rate >= 50,
        })
    return stats


@router.get("/analytics")
def analytics(exam_id: str, pass_percentage: float = 40, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    rows = _results_rows(db, exam_id)
    percentages = [_percentage(result) for result, _, _, _ in rows]
    total = len(rows)
    pass_count = sum(1 for value in percentages if value >= pass_percentage)
    bands = {"below_40": 0, "40_59": 0, "60_79": 0, "80_100": 0}
    for value in percentages:
        if value < 40:
            bands["below_40"] += 1
        elif value < 60:
            bands["40_59"] += 1
        elif value < 80:
            bands["60_79"] += 1
        else:
            bands["80_100"] += 1
    key_id = rows[0][0].answer_key_id if rows else None
    if not key_id:
        latest_key = db.query(AnswerKey).filter(AnswerKey.exam_id == exam_id).order_by(AnswerKey.created_at.desc()).first()
        key_id = latest_key.id if latest_key else None
    question_stats = _question_stats(db, rows, key_id)
    return {
        "exam_id": exam_id,
        "evaluated_pages": total,
        "average_score": round(sum(float(result.score) for result, _, _, _ in rows) / total, 2) if total else 0.0,
        "average_percentage": round(sum(percentages) / total, 2) if total else 0.0,
        "highest_percentage": max(percentages) if percentages else 0.0,
        "lowest_percentage": min(percentages) if percentages else 0.0,
        "pass_count": pass_count,
        "pass_percentage": pass_percentage,
        "grade_bands": bands,
        "questions": question_stats,
    }


@router.get("/calibration")
def calibration_summary(exam_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    page_rows = db.query(ScanPage, ScanBatch).join(ScanBatch, ScanPage.batch_id == ScanBatch.id).filter(ScanBatch.exam_id == exam_id).all()
    page_ids = [page.id for page, _ in page_rows]
    responses = db.query(ScanPageResponse).filter(ScanPageResponse.scan_page_id.in_(page_ids)).all() if page_ids else []
    weak_pages = [page for page, _ in page_rows if page.status == "needs_review"]
    unmatched_pages = [page for page, _ in page_rows if not page.sheet_code_detected]
    low_confidence = sum(1 for response in responses if float(response.confidence or 0) < 0.35)
    suggestions = []
    if unmatched_pages:
        suggestions.append(f"{len(unmatched_pages)} page(s) have no detected sheet code; verify print quality and QR placement.")
    if weak_pages:
        suggestions.append(f"{len(weak_pages)} page(s) need review; verify scanner resolution, focus, and registration marks.")
    if low_confidence:
        suggestions.append(f"{low_confidence} bubble response(s) have low confidence; recalibrate fill thresholds or print density.")
    return {
        "exam_id": exam_id,
        "pages_scanned": len(page_rows),
        "pages_needing_review": len(weak_pages),
        "pages_without_sheet_code": len(unmatched_pages),
        "low_confidence_responses": low_confidence,
        "suggestions": suggestions,
    }


@router.get("/calibration/thresholds")
def calibration_thresholds(db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    thresholds = get_thresholds(db)
    return {"thresholds": thresholds, "defaults": dict(DEFAULT_THRESHOLDS)}


@router.post("/calibration/analyze")
def analyze_calibration(payload: dict = Body(...), db: Session = Depends(get_db), actor: User = Depends(require_roles("admin","operator")), __: None = Depends(require_app_token)):
    page_id = payload.get("scan_page_id")
    page = db.get(ScanPage, page_id) if page_id else None
    if not page:
        raise HTTPException(status_code=404, detail="Scan page not found")
    batch = db.get(ScanBatch, page.batch_id)
    exam_id = payload.get("exam_id") or (batch.exam_id if batch else None)
    if not exam_id:
        raise HTTPException(status_code=400, detail="exam_id is required")
    layout = layout_for_page(db, page, exam_id)
    if not layout:
        raise HTTPException(status_code=400, detail="No template layout available for calibration")
    image_path = Path(page.processed_path or page.original_path)
    if not image_path.exists():
        raise HTTPException(status_code=404, detail="Calibration image not found")
    expected_option = str(payload.get("expected_option") or "A").strip().upper()[:1]
    results = detect_bubbles(load_image(image_path), layout, thresholds=DEFAULT_THRESHOLDS)
    filled_values = []
    blank_values = []
    for item in results:
        fills = item.get("fills") or {}
        if expected_option not in fills:
            continue
        filled_values.append(float(fills[expected_option]))
        blank_values.extend(float(value) for label, value in fills.items() if label != expected_option)
    if not filled_values or not blank_values:
        raise HTTPException(status_code=400, detail="Calibration sheet has no measurable bubbles")
    min_filled = min(filled_values)
    max_blank = max(blank_values)
    avg_filled = sum(filled_values) / len(filled_values)
    avg_blank = sum(blank_values) / len(blank_values)
    candidate = (min_filled + max_blank) / 2
    if not max_blank < candidate < min_filled:
        candidate = (avg_filled + avg_blank) / 2
    filled_thr = min(0.9, max(0.1, candidate))
    second_thr = min(0.7, max(0.06, filled_thr * 0.65))
    thresholds = save_thresholds(db, filled_thr, second_thr, page.id, exam_id)
    code = str(payload.get("calibration_code") or page.sheet_code_detected or "").strip()
    if code and not page.sheet_code_detected:
        page.sheet_code_detected = code[:64]
    _audit(db, actor.id, "analyze_calibration", "scan_page", page.id, {"thresholds": thresholds, "calibration_code": code})
    db.commit()
    return {
        "exam_id": exam_id,
        "scan_page_id": page.id,
        "calibration_code": code,
        "expected_option": expected_option,
        "samples": len(filled_values),
        "min_filled": round(min_filled, 4),
        "max_blank": round(max_blank, 4),
        "average_filled": round(avg_filled, 4),
        "average_blank": round(avg_blank, 4),
        "thresholds": thresholds,
    }
