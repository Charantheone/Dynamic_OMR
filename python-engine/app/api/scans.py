from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from app.database.db import get_db
from app.models.base_models import ScanBatch, ScanPage, Exam, AuditLog, User, GeneratedSheet, TemplateVersion, ScanPageResponse, AnswerKey, AnswerKeyItem, EvaluationResult
from app.core.security import require_app_token, require_roles
from app.core.config import settings
from app.omr.processor import analyze_page
from app.services.calibration import get_thresholds
from app.services.layout import layout_for_page
from datetime import datetime, timezone
from pathlib import Path
import uuid, json, base64, cv2, re
import pymupdf

router = APIRouter(prefix="/api/scans", tags=["scans"])


def _audit(db, actor_id, action, entity_type, entity_id, details):
    db.add(AuditLog(id=str(uuid.uuid4()), actor_user_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details_json=json.dumps(details), created_at=datetime.now(timezone.utc)))


@router.get("/batches")
def list_batches(exam_id: str | None = None, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    q = db.query(ScanBatch)
    if exam_id:
        q = q.filter(ScanBatch.exam_id == exam_id)
    rows = q.order_by(ScanBatch.created_at.desc()).limit(200).all()
    return [{"id":r.id,"exam_id":r.exam_id,"name":r.name,"source_type":r.source_type,"status":r.status,"total_pages":r.total_pages,"processed_pages":r.processed_pages,"failed_pages":r.failed_pages,"created_at":r.created_at.isoformat()} for r in rows]


@router.get("/batches/{batch_id}/pages")
def list_pages(batch_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    rows = db.query(ScanPage).filter(ScanPage.batch_id == batch_id).order_by(ScanPage.page_number.asc()).all()
    return [{"id":r.id,"batch_id":r.batch_id,"page_number":r.page_number,"original_path":r.original_path,"processed_path":r.processed_path,"sheet_code_detected":r.sheet_code_detected,"sheet_id":r.sheet_id,"sheet_slot":r.sheet_slot,"slot_count":r.slot_count,"status":r.status,"error_message":r.error_message} for r in rows]


def _split_two_up_image(path: Path) -> list[dict]:
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Unable to read image: {path}")
    h, w = image.shape[:2]
    slots = []
    if w >= h:
        # Landscape A4 with two portrait half-sheets side-by-side.
        mid = w // 2
        regions = [((0, 0, mid, h), 1), ((mid, 0, w, h), 2)]
    else:
        # Fallback: portrait scan split top/bottom.
        mid = h // 2
        regions = [((0, 0, w, mid), 1), ((0, mid, w, h), 2)]
    for (x1, y1, x2, y2), slot in regions:
        out = path.with_name(f"{path.stem}_s{slot}{path.suffix}")
        cv2.imwrite(str(out), image[y1:y2, x1:x2])
        slots.append({"path": out, "slot": slot, "slot_count": 2})
    return slots


def _save_upload_bytes(exam_code: str, batch_id: str, filename: str, content: bytes, two_up: bool = False) -> list[dict]:
    safe = Path(filename).name.replace(" ", "_")
    base = settings.resolved_data_dir / "Exams" / exam_code / "Scans" / "Original" / batch_id
    base.mkdir(parents=True, exist_ok=True)
    ext = Path(safe).suffix.lower()
    if ext == ".pdf":
        doc = pymupdf.open(stream=content, filetype="pdf")
        result = []
        for i, page in enumerate(doc, start=1):
            pix = page.get_pixmap(dpi=200)
            out = base / f"{Path(safe).stem}_p{i}.png"
            pix.save(str(out))
            if two_up:
                img = cv2.imread(str(out), cv2.IMREAD_COLOR)
                h, w = (img.shape[:2] if img is not None else (0, 0))
                if w > h * 1.1:
                    result.extend(_split_two_up_image(out))
                else:
                    result.append({"path": out, "slot": None, "slot_count": None})
            else:
                result.append({"path": out, "slot": None, "slot_count": None})
        doc.close()
        return result
    if ext in {".jpg", ".jpeg", ".png"}:
        out = base / safe
        out.write_bytes(content)
        if two_up:
            img = cv2.imread(str(out), cv2.IMREAD_COLOR)
            h, w = (img.shape[:2] if img is not None else (0, 0))
            if w > h * 1.1:
                return _split_two_up_image(out)
        return [{"path": out, "slot": None, "slot_count": None}]
    raise HTTPException(status_code=400, detail="Unsupported file type. Use PDF/JPG/PNG.")


def _sheet_code_prefix(filename: str) -> str | None:
    match = re.search(r"([0-9a-f]{8})", Path(filename).stem, flags=re.IGNORECASE)
    return match.group(1).lower() if match else None


def _assign_generated_sheet(db, exam_id: str, filename: str, slot: int | None, slot_count: int | None, used_sheet_ids: set[str]):
    prefix = _sheet_code_prefix(filename)
    query = db.query(GeneratedSheet).filter(GeneratedSheet.exam_id == exam_id)
    if slot_count == 2:
        query = query.filter(GeneratedSheet.sheets_per_page == 2)
    else:
        query = query.filter(GeneratedSheet.sheets_per_page == 1)
    if prefix:
        by_code = query.filter(GeneratedSheet.sheet_code.like(f"{prefix}%")).order_by(GeneratedSheet.created_at.asc()).all()
        if slot_count == 2 and by_code:
            group_id = by_code[0].sheet_group_id
            group = db.query(GeneratedSheet).filter(GeneratedSheet.sheet_group_id == group_id).order_by(GeneratedSheet.sheet_slot.asc()).all()
            for candidate in group:
                if candidate.sheet_slot == slot and candidate.id not in used_sheet_ids:
                    used_sheet_ids.add(candidate.id)
                    return candidate
            for candidate in group:
                if candidate.id not in used_sheet_ids:
                    used_sheet_ids.add(candidate.id)
                    return candidate
        elif by_code:
            for candidate in by_code:
                if candidate.id not in used_sheet_ids:
                    used_sheet_ids.add(candidate.id)
                    return candidate
    candidates = query.order_by(GeneratedSheet.created_at.asc(), GeneratedSheet.id.asc()).all()
    if slot_count == 2:
        group_ids = []
        for candidate in candidates:
            if candidate.sheet_group_id and candidate.sheet_group_id not in group_ids:
                group_ids.append(candidate.sheet_group_id)
        for group_id in group_ids:
            group = db.query(GeneratedSheet).filter(GeneratedSheet.sheet_group_id == group_id).order_by(GeneratedSheet.sheet_slot.asc()).all()
            if len(group) == slot_count and all(c.id not in used_sheet_ids for c in group):
                chosen = next((c for c in group if c.sheet_slot == slot), group[0])
                used_sheet_ids.add(chosen.id)
                return chosen
        return None
    for candidate in candidates:
        if candidate.id not in used_sheet_ids:
            used_sheet_ids.add(candidate.id)
            return candidate
    return None


@router.post("/batches/upload-base64")
def upload_batch_base64(payload: dict = Body(...), db: Session = Depends(get_db), actor: User = Depends(require_roles("admin","operator")), __: None = Depends(require_app_token)):
    exam_id = payload.get("exam_id")
    filename = payload.get("filename") or "upload"
    b64 = payload.get("content_base64")
    if not exam_id or not b64:
        raise HTTPException(status_code=400, detail="exam_id and content_base64 are required")
    exam = db.get(Exam, exam_id)
    if not exam or exam.is_deleted:
        raise HTTPException(status_code=404, detail="Exam not found")
    try:
        content = base64.b64decode(b64)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid file content")
    batch = ScanBatch(id=str(uuid.uuid4()), exam_id=exam_id, name=Path(filename).name, source_type="upload", status="uploaded", total_pages=0, processed_pages=0, failed_pages=0, created_by=actor.id, created_at=datetime.now(timezone.utc))
    db.add(batch)
    db.flush()
    two_up = db.query(GeneratedSheet.id).filter(GeneratedSheet.exam_id == exam_id, GeneratedSheet.sheets_per_page == 2).first() is not None
    paths = _save_upload_bytes(exam.code, batch.id, filename, content, two_up=two_up)
    used_sheet_ids: set[str] = set()
    for i, item in enumerate(paths, start=1):
        sheet = _assign_generated_sheet(db, exam_id, filename, item["slot"], item["slot_count"], used_sheet_ids)
        db.add(ScanPage(id=str(uuid.uuid4()), batch_id=batch.id, page_number=i, original_path=str(item["path"]), sheet_id=sheet.id if sheet else None, sheet_slot=item["slot"], slot_count=item["slot_count"], sheet_code_detected=sheet.sheet_code if sheet else None, status="pending", created_at=datetime.now(timezone.utc)))
    batch.total_pages = len(paths)
    batch.status = "pending"
    _audit(db, actor.id, "upload_scan_batch", "scan_batch", batch.id, {"filename": filename, "pages": len(paths)})
    db.commit()
    return {"id": batch.id, "total_pages": batch.total_pages}


@router.post("/batches/{batch_id}/process")
def process_batch(batch_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles("admin","operator")), __: None = Depends(require_app_token)):
    batch = db.get(ScanBatch, batch_id)
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    exam = db.get(Exam, batch.exam_id) if batch.exam_id else None
    exam_code = exam.code if exam else "UNKNOWN"
    processed_dir = settings.resolved_data_dir / "Exams" / exam_code / "Scans" / "Processed" / batch.id
    pages = db.query(ScanPage).filter(ScanPage.batch_id == batch_id).order_by(ScanPage.page_number.asc()).all()
    thresholds = get_thresholds(db)
    processed = 0
    failed = 0
    for page in pages:
        try:
            # First pass to get QR / alignment
            expect_qr = page.sheet_id is None
            first = analyze_page(Path(page.original_path), processed_dir, layout=None, thresholds=thresholds, expect_qr=expect_qr)
            page.processed_path = first.get("processed_path")
            page.sheet_code_detected = first.get("qr_text") or page.sheet_code_detected
            layout = layout_for_page(db, page, batch.exam_id)
            result = first
            if layout:
                result = analyze_page(Path(page.original_path), processed_dir, layout=layout, thresholds=thresholds, expect_qr=expect_qr)
                page.processed_path = result.get("processed_path")
                page.sheet_code_detected = result.get("qr_text") or page.sheet_code_detected
            page.status = result.get("status", "processed")
            page.error_message = result.get("error_message")
            # clear old responses
            db.query(ScanPageResponse).filter(ScanPageResponse.scan_page_id == page.id).delete()
            for r in result.get("responses", []):
                db.add(ScanPageResponse(id=str(uuid.uuid4()), scan_page_id=page.id, question_number=r["question_number"], selected_option=r.get("selected_option"), confidence=float(r.get("confidence",0.0)), is_multiple=bool(r.get("is_multiple")), is_blank=bool(r.get("is_blank")), created_at=datetime.now(timezone.utc)))
            if page.status in {"failed", "rejected"}:
                failed += 1
            else:
                processed += 1
            if page.sheet_code_detected:
                gs = db.query(GeneratedSheet).filter(GeneratedSheet.sheet_code == page.sheet_code_detected).first()
                if gs:
                    gs.status = "scanned"
        except Exception as e:
            page.status = "failed"
            page.error_message = str(e)
            failed += 1
    batch.processed_pages = processed
    batch.failed_pages = failed
    batch.status = "completed" if failed == 0 else "completed_with_errors"
    _audit(db, actor.id, "process_scan_batch", "scan_batch", batch.id, {"processed": processed, "failed": failed})
    db.commit()
    return {"status": batch.status, "processed": processed, "failed": failed, "total": len(pages)}


@router.get("/pages/{page_id}/responses")
def page_responses(page_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    rows = db.query(ScanPageResponse).filter(ScanPageResponse.scan_page_id == page_id).order_by(ScanPageResponse.question_number.asc()).all()
    return [{"question_number":r.question_number,"selected_option":r.selected_option,"confidence":r.confidence,"is_multiple":r.is_multiple,"is_blank":r.is_blank} for r in rows]


@router.get("/pages/{page_id}/image")
def page_image(page_id: str, variant: str = "processed", db: Session = Depends(get_db), _: User = Depends(require_roles("admin","operator","viewer")), __: None = Depends(require_app_token)):
    if variant not in {"processed", "original"}:
        raise HTTPException(status_code=400, detail="variant must be processed or original")
    page = db.get(ScanPage, page_id)
    if not page:
        raise HTTPException(status_code=404, detail="Scan page not found")
    path_value = page.processed_path if variant == "processed" and page.processed_path else page.original_path
    path = Path(path_value)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Image file not found")
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(status_code=400, detail="Image file cannot be read")
    h, w = img.shape[:2]
    if w > 1000:
        scale = 1000 / w
        img = cv2.resize(img, (1000, max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
    ok, encoded = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 82])
    if not ok:
        raise HTTPException(status_code=500, detail="Unable to encode image preview")
    return {"mime": "image/jpeg", "filename": path.name, "content_base64": base64.b64encode(encoded.tobytes()).decode("ascii")}
