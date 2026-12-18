from __future__ import annotations

import json
from sqlalchemy.orm import Session

from app.models.base_models import GeneratedSheet, OmrTemplate, ScanPage, TemplateVersion


def layout_for_page(db: Session, page: ScanPage, exam_id: str | None) -> dict | None:
    def _payload(version: TemplateVersion, sheet_id: str | None):
        lj = {}
        if version.layout_json:
            try:
                lj = json.loads(version.layout_json)
            except Exception:
                lj = {}
        return {
            "template_version_id": version.id,
            "sheet_id": sheet_id,
            "total_questions": version.total_questions,
            "options_per_question": version.options_per_question,
            "columns_count": version.columns_count,
            "bubble_radius_mm": version.bubble_radius_mm,
            "layout_json": lj,
        }

    if page.sheet_id:
        sheet = db.get(GeneratedSheet, page.sheet_id)
        if sheet:
            version = db.get(TemplateVersion, sheet.template_version_id)
            if version:
                return _payload(version, sheet.id)
    if page.sheet_code_detected:
        code = page.sheet_code_detected.split("|", 1)[0].strip()
        sheet = db.query(GeneratedSheet).filter(GeneratedSheet.sheet_code == code).first()
        if sheet:
            version = db.get(TemplateVersion, sheet.template_version_id)
            if version:
                return _payload(version, sheet.id)

    if exam_id:
        template = db.query(OmrTemplate).filter(OmrTemplate.exam_id == exam_id, OmrTemplate.is_active == True).order_by(OmrTemplate.updated_at.desc()).first()  # noqa: E712
        if template:
            version = db.query(TemplateVersion).filter(TemplateVersion.template_id == template.id).order_by(TemplateVersion.version_number.desc()).first()
            if version:
                return _payload(version, None)
    return None
