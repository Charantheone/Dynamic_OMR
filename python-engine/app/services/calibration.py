from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.base_models import AppSetting

THRESHOLD_KEY = "omr_thresholds"
DEFAULT_THRESHOLDS = {"filled_thr": 0.28, "second_thr": 0.18}


def get_thresholds(db: Session) -> dict[str, float]:
    row = db.get(AppSetting, THRESHOLD_KEY)
    if row and row.value:
        try:
            data = json.loads(row.value)
            return {
                "filled_thr": float(data.get("filled_thr", DEFAULT_THRESHOLDS["filled_thr"])),
                "second_thr": float(data.get("second_thr", DEFAULT_THRESHOLDS["second_thr"])),
            }
        except (TypeError, ValueError, json.JSONDecodeError):
            pass
    return dict(DEFAULT_THRESHOLDS)


def save_thresholds(db: Session, filled_thr: float, second_thr: float, source_page_id: str, exam_id: str | None) -> dict[str, float]:
    value = json.dumps({
        "filled_thr": round(float(filled_thr), 4),
        "second_thr": round(float(second_thr), 4),
        "source_page_id": source_page_id,
        "exam_id": exam_id,
        "calibrated_at": datetime.now(timezone.utc).isoformat(),
    })
    now = datetime.now(timezone.utc)
    row = db.get(AppSetting, THRESHOLD_KEY)
    if row:
        row.value = value
        row.updated_at = now
    else:
        db.add(AppSetting(key=THRESHOLD_KEY, value=value, updated_at=now))
    db.flush()
    return {"filled_thr": round(float(filled_thr), 4), "second_thr": round(float(second_thr), 4)}
