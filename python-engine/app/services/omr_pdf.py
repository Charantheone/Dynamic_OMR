from __future__ import annotations
from io import BytesIO
from pathlib import Path
import json
import pymupdf
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from app.services.template_geometry import (
    FOOTER_REG_CENTER_BASELINE_OFFSET_MM,
    FOOTER_TEXT_CLEARANCE_MM,
    STUDENT_FIELD_BOTTOM_OFFSET_MM,
    STUDENT_FIELD_H_MM,
    STUDENT_FIRST_ROW_OFFSET_MM,
    STUDENT_ROW_H_MM,
    compute_layout,
)

PAGE_W, PAGE_H = A4  # points (portrait)



def _layout_from_version(template_version: dict) -> dict:
    lj = template_version.get("layout_json")
    if isinstance(lj, str):
        try:
            lj = json.loads(lj)
        except Exception:
            lj = None
    if isinstance(lj, dict) and lj.get("positions"):
        return lj
    return compute_layout({
        "total_questions": int(template_version.get("total_questions", 0)),
        "options_per_question": int(template_version.get("options_per_question", 4)),
        "columns_count": int(template_version.get("columns_count", 2)),
        "bubble_radius_mm": float(template_version.get("bubble_radius_mm", 3.0)),
        "layout_json": lj or {},
        "layout_mode": (lj or {}).get("layout_mode", "standard"),
    }, allow_multi_page=True)


def _draw_page(c: canvas.Canvas, *, exam: dict, student: dict, template_version: dict, sheet_code: str, layout: dict, page: dict, calibration: bool):
    cfg = layout["config"]
    regions = layout["regions_mm"]
    margins = layout["margins_mm"]
    page_num = int(page.get("page_number", 1))
    total_pages = len(layout.get("pages") or [page])

    # registration marks
    mark = 5 * mm
    for m in layout.get("registration_marks", []):
        c.setFillColorRGB(0, 0, 0)
        c.rect(m["x_mm"]*mm, m["y_mm"]*mm, m["size_mm"]*mm, m["size_mm"]*mm, fill=1, stroke=0)

    # border
    c.setStrokeColorRGB(0.2, 0.2, 0.2)
    c.rect(margins["margin_left_mm"]*mm, margins["margin_bottom_mm"]*mm,
           (layout["page"]["width_mm"] - margins["margin_left_mm"] - margins["margin_right_mm"])*mm,
           (layout["page"]["height_mm"] - margins["margin_top_mm"] - margins["margin_bottom_mm"])*mm, fill=0, stroke=1)

    # header
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(105*mm, (regions["header_top"] - 7)*mm, (exam.get("name") or "Examination")[:80])
    c.setFont("Helvetica", 9)
    c.drawCentredString(105*mm, (regions["header_top"] - 13)*mm, f"Code: {exam.get('code','')}  Academic Year: {exam.get('academic_year','')}  Date: {exam.get('exam_date') or ''}")
    c.line(margins["margin_left_mm"]*mm, regions["header_bottom"]*mm, (210-margins["margin_right_mm"])*mm, regions["header_bottom"]*mm)

    # student/info block (dynamic layout; no QR)
    c.setFont("Helvetica", 9)
    left = margins["margin_left_mm"]
    right = layout["page"]["width_mm"] - margins["margin_right_mm"]
    full_w = right - left
    label_w = 30.0
    field_h = STUDENT_FIELD_H_MM
    row_h = STUDENT_ROW_H_MM
    y_top = regions["header_bottom"] - STUDENT_FIRST_ROW_OFFSET_MM

    # Row 1: Student Name (full width)
    y = y_top
    c.drawString((left + 2)*mm, y*mm, "Student Name:")
    name_x = left + label_w + 2
    name_w = full_w - label_w - 4
    c.rect(name_x*mm, (y-STUDENT_FIELD_BOTTOM_OFFSET_MM)*mm, name_w*mm, field_h*mm, fill=0, stroke=1)
    c.drawString((name_x + 1.5)*mm, y*mm, str(student.get("name", ""))[:80])

    # Row 2: Hall Ticket + Registration (side by side)
    y = y_top - row_h
    mid = left + full_w/2
    c.drawString((left + 2)*mm, y*mm, "Hall Ticket No.:")
    ht_x = left + label_w + 2
    ht_w = (full_w/2) - label_w - 6
    c.rect(ht_x*mm, (y-STUDENT_FIELD_BOTTOM_OFFSET_MM)*mm, ht_w*mm, field_h*mm, fill=0, stroke=1)
    c.drawString((ht_x + 1.5)*mm, y*mm, str(student.get("hall_ticket_number", ""))[:30])
    c.drawString((mid + 2)*mm, y*mm, "Registration No.:")
    reg_x = mid + label_w + 2
    reg_w = right - reg_x - 2
    c.rect(reg_x*mm, (y-STUDENT_FIELD_BOTTOM_OFFSET_MM)*mm, reg_w*mm, field_h*mm, fill=0, stroke=1)
    c.drawString((reg_x + 1.5)*mm, y*mm, str(student.get("registration_number", ""))[:30])

    # Row 3: Class/Group
    y = y_top - row_h*2
    c.drawString((left + 2)*mm, y*mm, "Class/Group:")
    cg_x = left + label_w + 2
    cg_w = full_w - label_w - 4
    c.rect(cg_x*mm, (y-STUDENT_FIELD_BOTTOM_OFFSET_MM)*mm, cg_w*mm, field_h*mm, fill=0, stroke=1)
    c.drawString((cg_x + 1.5)*mm, y*mm, str(f"{student.get('class_name','')} {student.get('group_name','')}".strip())[:80])

    # Row 4: Institution (separate)
    y = y_top - row_h*3
    c.drawString((left + 2)*mm, y*mm, "Institution:")
    inst_x = left + label_w + 2
    inst_w = full_w - label_w - 4
    c.rect(inst_x*mm, (y-STUDENT_FIELD_BOTTOM_OFFSET_MM)*mm, inst_w*mm, field_h*mm, fill=0, stroke=1)
    c.drawString((inst_x + 1.5)*mm, y*mm, str(student.get("institution_name", ""))[:90])

    # Instructions row (separate; confined to instructions zone)
    inst_top = regions["student_bottom"]
    inst_bottom = regions["instructions_bottom"]
    c.setFont("Helvetica-Bold", 8)
    c.drawString((left + 2)*mm, (inst_top - 3.8)*mm, "Instructions:")
    c.setFont("Helvetica", 6.8)
    inst = "Use blue/black ball pen. Fill bubbles completely. Do not tick/cross."
    max_w = (full_w - 26) * mm
    words = inst.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if c.stringWidth(trial, "Helvetica", 6.8) <= max_w:
            cur = trial
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    max_lines = max(1, int(((inst_top - inst_bottom) - 5.0) / 3.2))
    y_line = inst_top - 3.8
    for line in lines[:max_lines]:
        if y_line < inst_bottom + 1.2:
            break
        c.drawString((left + 24)*mm, y_line*mm, line)
        y_line -= 3.2
    c.line(margins["margin_left_mm"]*mm, inst_bottom*mm, (210-margins["margin_right_mm"])*mm, inst_bottom*mm)

    positions = [p for p in layout.get("positions", []) if int(p.get("page", 1)) == page_num]
    cols = int(cfg["columns_count"])
    options = int(cfg["options_per_question"])
    radius = float(cfg["bubble_radius_mm"])
    col_w = (regions["question_area_w_mm"] - cfg["column_gap_mm"] * (cols - 1)) / cols
    reference = layout.get("reference") if isinstance(layout.get("reference"), dict) else None
    labels_inside = bool(layout.get("option_labels_inside_bubbles"))

    if reference and reference.get("enabled"):
        c.setStrokeColorRGB(0.35, 0.35, 0.35)
        c.setLineWidth(layout.get("border_line_width_mm", 0.35))
        for panel in reference.get("panels_mm", []):
            c.rect(float(panel["left"]) * mm, float(panel["bottom"]) * mm,
                   (float(panel["right"]) - float(panel["left"])) * mm,
                   (float(panel["top"]) - float(panel["bottom"])) * mm, fill=0, stroke=1)
            qx = float(panel["question_number_right"]) * mm
            c.line(qx, float(panel["bottom"]) * mm, qx, float(panel["top"]) * mm)
    else:
        # option headers per column (draw from stored geometry, aligned to top row)
        c.setFont("Helvetica", 7)
        for col in range(cols):
            col_positions = [p for p in positions if ((int(p["question"]) - int(page["question_start"])) // int(cfg["rows_per_col"])) == col and int(p["option_index"]) < options]
            if not col_positions:
                continue
            sample_q = min(int(p["question"]) for p in col_positions)
            sample = [pp for pp in positions if int(pp["question"]) == sample_q and ((int(pp["question"]) - int(page["question_start"])) // int(cfg["rows_per_col"])) == col]
            if not sample:
                continue
            header_y_mm = max(float(pp["y_mm"]) + float(pp["r_mm"]) + 0.8 for pp in sample)
            header_y_mm = min(header_y_mm, regions["question_top"] - 1.0)
            for oi in range(options):
                p = next((pp for pp in sample if int(pp["option_index"]) == oi), None)
                if p:
                    c.drawCentredString(float(p["x_mm"]) * mm, header_y_mm * mm, chr(ord("A") + oi))

    c.setStrokeColorRGB(0, 0, 0)
    c.setFillColorRGB(0, 0, 0)
    c.setLineWidth(0.6)
    c.setFont("Helvetica", 7)
    for p in positions:
        x = float(p["x_mm"]) * mm
        y = float(p["y_mm"]) * mm
        r = float(p["r_mm"]) * mm
        c.circle(x, y, r, fill=0, stroke=1)
        if labels_inside:
            c.setFont("Helvetica-Bold", 5.2)
            c.drawCentredString(x, y - (0.65 * mm), str(p["option_label"]))
            c.setFont("Helvetica", 7)
        if int(p["option_index"]) == 0:
            qx = p.get("question_label_x_mm")
            if qx is None:
                c.drawRightString(x - (r + 1.2 * mm), y - 0.7 * mm, str(p["question"]))
            else:
                c.drawCentredString(float(qx) * mm, y - 0.7 * mm, str(p["question"]))
    if calibration:
        c.setFillColorRGB(0, 0, 0)
        for p in positions:
            if int(p["option_index"]) == 0:
                c.circle(p["x_mm"] * mm, p["y_mm"] * mm, p["r_mm"] * mm * 0.82, fill=1, stroke=0)

    if not (reference and reference.get("enabled")):
        # column separators / right-side boundary
        c.setStrokeColorRGB(0.4, 0.4, 0.4)
        c.setLineWidth(layout.get("border_line_width_mm", 0.35))
        for col in range(1, cols):
            sep_x = margins["margin_left_mm"] + col * (col_w + cfg["column_gap_mm"]) - (cfg["column_gap_mm"] / 2)
            c.setDash(2, 2)
            c.line(sep_x * mm, (margins["margin_bottom_mm"] + cfg.get("footer_h_mm",10) + 2)*mm, sep_x * mm, regions["question_top"]*mm)
            c.setDash()
        c.setDash()
        c.line(((layout["page"]["width_mm"] - margins["margin_right_mm"])) * mm,
               (margins["margin_bottom_mm"] + cfg.get("footer_h_mm",10) + 2)*mm,
               ((layout["page"]["width_mm"] - margins["margin_right_mm"])) * mm,
               regions["question_top"]*mm)

    # footer (confined to footer zone; kept above registration marks)
    reg_size = float(layout.get("registration_mark_size_mm", 5.0))
    footer_y = layout.get(
        "footer_text_y_mm",
        margins["margin_bottom_mm"] + (reg_size / 2) + FOOTER_REG_CENTER_BASELINE_OFFSET_MM,
    )
    left_safe = float(layout.get(
        "footer_left_x_mm",
        margins["margin_left_mm"] + reg_size + FOOTER_TEXT_CLEARANCE_MM,
    ))
    right_safe = float(layout.get(
        "footer_right_x_mm",
        210 - margins["margin_right_mm"] - reg_size - FOOTER_TEXT_CLEARANCE_MM,
    ))
    c.setFont("Helvetica", 5.5)
    cal_text = "  Calibration" if calibration else ""
    footer_left = f"Sheet ID: {sheet_code}{cal_text}"
    footer_right = "Do not fold or damage registration marks"
    max_left_w = (95 - (reg_size + 2)) * mm
    if c.stringWidth(footer_left, "Helvetica", 5.5) > max_left_w:
        keep = footer_left
        while keep and c.stringWidth(keep + "...", "Helvetica", 5.5) > max_left_w:
            keep = keep[:-1]
        footer_left = keep.rstrip() + "..."
    c.drawString(left_safe*mm, footer_y*mm, footer_left)
    c.drawRightString(right_safe*mm, footer_y*mm, footer_right)


def build_sheet_pdf(*, out_path, exam: dict, student: dict, template_version: dict, sheet_code: str, calibration: bool = False) -> dict:
    if isinstance(out_path, Path):
        out_path.parent.mkdir(parents=True, exist_ok=True)
    layout = _layout_from_version(template_version)
    c = canvas.Canvas(str(out_path) if isinstance(out_path, Path) else out_path, pagesize=A4)
    c.setTitle("OMR Sheet")
    c.setAuthor("Dynamic OMR Evaluation System")

    pages = layout.get("pages") or [{"page_number": 1, "question_start": 1, "question_end": template_version.get("total_questions", 0), "positions_count": len(layout.get("positions", []))}]
    for page in pages:
        _draw_page(c, exam=exam, student=student, template_version=template_version, sheet_code=sheet_code, layout=layout, page=page, calibration=calibration)
        c.showPage()
    c.save()

    return {
        "sheet_code": sheet_code,
        "pdf_path": str(out_path) if isinstance(out_path, Path) else None,
        "positions_count": len(layout.get("positions", [])),
        "pages_count": len(pages),
        "layout": layout,
    }


def build_two_up_sheet_pdf(*, out_path: Path, exam: dict, entries: list[dict], template_version: dict) -> dict:
    # Two portrait A4 OMRs placed side-by-side on one landscape A4 sheet (no distortion).
    if not 1 <= len(entries) <= 2:
        raise ValueError("two-up sheet requires one or two entries")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    slots = []
    for slot, entry in enumerate(entries, start=1):
        buffer = BytesIO()
        meta = build_sheet_pdf(
            out_path=buffer,
            exam=exam,
            student=entry["student"],
            template_version=template_version,
            sheet_code=entry["sheet_code"],
            calibration=bool(entry.get("calibration", False)),
        )
        if meta["pages_count"] != 1:
            raise ValueError("two-up sheet supports single-page templates only")
        slots.append({"slot": slot, "sheet_code": entry["sheet_code"], "buffer": buffer, "meta": meta})
    output = pymupdf.open()
    page_w, page_h = A4  # portrait points
    page = output.new_page(width=page_h, height=page_w)  # landscape A4
    slot_w = page_h / 2
    for slot in slots:
        source = pymupdf.open(stream=slot["buffer"].getvalue(), filetype="pdf")
        left = 0 if slot["slot"] == 1 else slot_w
        rect = pymupdf.Rect(left, 0, left + slot_w, page_w)
        page.show_pdf_page(rect, source, 0, keep_proportion=True)
        source.close()
        slot["buffer"].close()
    output.set_metadata({"title": "OMR Sheet (2-up)", "author": "Dynamic OMR Evaluation System"})
    output.save(str(out_path))
    output.close()
    return {
        "pdf_path": str(out_path),
        "pages_count": 1,
        "sheets_per_page": 2,
        "slots": [{"slot": s["slot"], "sheet_code": s["sheet_code"], "positions_count": s["meta"]["positions_count"]} for s in slots],
        "layout": slots[0]["meta"]["layout"],
    }
