from datetime import datetime, timezone
import uuid

from sqlalchemy.orm import Session

from app.models.base_models import AnswerKey, AnswerKeyItem, EvaluationResult, ScanPage, ScanPageResponse


def score_scan_page(db: Session, page_id: str, answer_key_id: str) -> dict:
    page = db.get(ScanPage, page_id)
    key = db.get(AnswerKey, answer_key_id)
    if not page or not key:
        raise ValueError("Scan page or answer key not found")

    items = db.query(AnswerKeyItem).filter(AnswerKeyItem.answer_key_id == key.id).all()
    key_map = {item.question_number: item for item in items}
    responses = db.query(ScanPageResponse).filter(ScanPageResponse.scan_page_id == page.id).all()
    resp_map = {response.question_number: response for response in responses}

    correct = wrong = blank = multiple = 0
    score = 0.0
    max_score = 0.0
    for question_number, item in key_map.items():
        max_score += float(item.marks)
        response = resp_map.get(question_number)
        if not response or response.is_blank:
            blank += 1
            continue
        if response.is_multiple:
            multiple += 1
            continue
        if (response.selected_option or "").upper() == item.correct_option.upper():
            correct += 1
            score += float(item.marks)
        else:
            wrong += 1

    db.query(EvaluationResult).filter(
        EvaluationResult.scan_page_id == page.id,
        EvaluationResult.answer_key_id == key.id,
    ).delete()
    result = EvaluationResult(
        id=str(uuid.uuid4()),
        scan_page_id=page.id,
        exam_id=key.exam_id,
        answer_key_id=key.id,
        total_questions=len(key_map),
        correct_count=correct,
        wrong_count=wrong,
        blank_count=blank,
        multiple_count=multiple,
        score=score,
        max_score=max_score,
        created_at=datetime.now(timezone.utc),
    )
    db.add(result)
    db.flush()
    return {
        "id": result.id,
        "scan_page_id": page.id,
        "answer_key_id": key.id,
        "total_questions": len(key_map),
        "correct": correct,
        "wrong": wrong,
        "blank": blank,
        "multiple": multiple,
        "score": score,
        "max_score": max_score,
    }
