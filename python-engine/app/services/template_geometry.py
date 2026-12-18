from __future__ import annotations

from dataclasses import dataclass
from math import ceil
from typing import Any

PAGE_W_MM = 210.0
PAGE_H_MM = 297.0
MIN_BUBBLE_RADIUS_MM = 1.5
MAX_BUBBLE_RADIUS_MM = 6.0
MIN_VERTICAL_GAP_MM = 0.3
MIN_HORIZONTAL_GAP_MM = 0.8
QUESTION_LABEL_W_MM = 8.5
OPTION_LABEL_H_MM = 4.0
MIN_BUBBLE_TO_LINE_CLEARANCE_MM = 2.0
BORDER_LINE_WIDTH_MM = 0.35  # ~1pt drawing stroke
COLUMN_RIGHT_SAFE_MM = MIN_BUBBLE_TO_LINE_CLEARANCE_MM + (BORDER_LINE_WIDTH_MM / 2)
STUDENT_FIRST_ROW_OFFSET_MM = 4.5
STUDENT_ROW_H_MM = 7.0
STUDENT_FIELD_H_MM = 5.5
STUDENT_FIELD_BOTTOM_OFFSET_MM = 1.5
FOOTER_REG_CENTER_BASELINE_OFFSET_MM = 0.8
FOOTER_TEXT_CLEARANCE_MM = 2.0

REFERENCE_QUESTIONS_PER_SECTION = 50
REFERENCE_ROWS_PER_COLUMN = (13, 13, 13, 11)
REFERENCE_GRID_HEIGHT_MM = PAGE_H_MM / 2.0
REFERENCE_PIXEL_SCALE_MM = REFERENCE_GRID_HEIGHT_MM / 410.0
REFERENCE_GRID_WIDTH_MM = 486.0 * REFERENCE_PIXEL_SCALE_MM
REFERENCE_PANEL_WIDTH_MM = 117.0 * REFERENCE_PIXEL_SCALE_MM
REFERENCE_PANEL_GAP_MM = 6.0 * REFERENCE_PIXEL_SCALE_MM
REFERENCE_NUMBER_STRIP_WIDTH_MM = 23.0 * REFERENCE_PIXEL_SCALE_MM
REFERENCE_BUBBLE_RADIUS_MM = 7.5 * REFERENCE_PIXEL_SCALE_MM
REFERENCE_ROW_PITCH_MM = 31.0 * REFERENCE_PIXEL_SCALE_MM
REFERENCE_OPTION_PITCH_MM = 21.5 * REFERENCE_PIXEL_SCALE_MM
REFERENCE_TOP_PAD_MM = 19.0 * REFERENCE_PIXEL_SCALE_MM
REFERENCE_BOTTOM_PAD_MM = 20.0 * REFERENCE_PIXEL_SCALE_MM
REFERENCE_SIDE_GAP_MM = (
    REFERENCE_PANEL_WIDTH_MM
    - REFERENCE_NUMBER_STRIP_WIDTH_MM
    - (2 * REFERENCE_BUBBLE_RADIUS_MM)
    - (3 * REFERENCE_OPTION_PITCH_MM)
) / 2.0


def _f(v: Any, default: float) -> float:
    try:
        return float(v)
    except Exception:
        return default


def _i(v: Any, default: int) -> int:
    try:
        return int(v)
    except Exception:
        return default


def normalize_layout_config(version: dict[str, Any]) -> dict[str, Any]:
    total = _i(version.get("total_questions"), 50)
    options = _i(version.get("options_per_question"), 4)
    cols = _i(version.get("columns_count"), 2)
    radius = _f(version.get("bubble_radius_mm"), 3.0)
    mode = str(version.get("layout_mode") or (version.get("layout_json") or {}).get("layout_mode") or "standard").lower()
    if mode not in {"standard", "compact", "multi_page", "ultra_compact", "reference"}:
        mode = "standard"
    lj = version.get("layout_json") or {}
    if mode == "reference":
        defaults = dict(margin_top_mm=10.0, margin_bottom_mm=10.0,
                        margin_left_mm=(PAGE_W_MM - REFERENCE_GRID_WIDTH_MM) / 2.0,
                        margin_right_mm=(PAGE_W_MM - REFERENCE_GRID_WIDTH_MM) / 2.0,
                        header_h_mm=28.0, student_h_mm=40.0, instructions_h_mm=12.0, footer_h_mm=10.0,
                        column_gap_mm=REFERENCE_PANEL_GAP_MM,
                        row_gap_mm=REFERENCE_ROW_PITCH_MM - (2 * REFERENCE_BUBBLE_RADIUS_MM),
                        horizontal_gap_mm=REFERENCE_OPTION_PITCH_MM - (2 * REFERENCE_BUBBLE_RADIUS_MM))
        radius = REFERENCE_BUBBLE_RADIUS_MM
        cols = 4
        options = 4
    elif mode == "ultra_compact":
        defaults = dict(margin_top_mm=8.0, margin_bottom_mm=8.0, margin_left_mm=8.0, margin_right_mm=8.0,
                        header_h_mm=18.0, student_h_mm=26.0, instructions_h_mm=8.0, footer_h_mm=10.0,
                        column_gap_mm=3.0, row_gap_mm=0.4, horizontal_gap_mm=0.8)
    elif mode == "compact":
        defaults = dict(margin_top_mm=10.0, margin_bottom_mm=10.0, margin_left_mm=10.0, margin_right_mm=10.0,
                        header_h_mm=24.0, student_h_mm=34.0, instructions_h_mm=10.0, footer_h_mm=8.0,
                        column_gap_mm=4.0, row_gap_mm=1.0, horizontal_gap_mm=1.2)
    else:
        defaults = dict(margin_top_mm=10.0, margin_bottom_mm=10.0, margin_left_mm=12.0, margin_right_mm=12.0,
                        header_h_mm=28.0, student_h_mm=40.0, instructions_h_mm=12.0, footer_h_mm=10.0,
                        column_gap_mm=6.0, row_gap_mm=1.2, horizontal_gap_mm=2.0)
    cfg = {
        "layout_mode": mode,
        "page_size": "A4",
        "orientation": "portrait",
        "page_width_mm": PAGE_W_MM,
        "page_height_mm": PAGE_H_MM,
        "margin_top_mm": _f(lj.get("margin_top_mm"), defaults["margin_top_mm"]),
        "margin_bottom_mm": _f(lj.get("margin_bottom_mm"), defaults["margin_bottom_mm"]),
        "margin_left_mm": _f(lj.get("margin_left_mm"), defaults["margin_left_mm"]),
        "margin_right_mm": _f(lj.get("margin_right_mm"), defaults["margin_right_mm"]),
        "header_h_mm": _f(lj.get("header_h_mm"), defaults["header_h_mm"]),
        "student_h_mm": _f(lj.get("student_h_mm"), defaults["student_h_mm"]),
        "instructions_h_mm": _f(lj.get("instructions_h_mm"), defaults["instructions_h_mm"]),
        "footer_h_mm": _f(lj.get("footer_h_mm"), defaults["footer_h_mm"]),
        "column_gap_mm": _f(lj.get("column_gap_mm"), defaults["column_gap_mm"]),
        "row_gap_mm": _f(lj.get("row_gap_mm"), defaults["row_gap_mm"]),
        "horizontal_gap_mm": _f(lj.get("horizontal_gap_mm"), defaults["horizontal_gap_mm"]),
        "column_right_safe_mm": _f(lj.get("column_right_safe_mm"), COLUMN_RIGHT_SAFE_MM),
        "questions_per_page": _i(lj.get("questions_per_page"), total),
    }
    if cfg["questions_per_page"] <= 0:
        cfg["questions_per_page"] = total
    cfg["questions_per_page"] = min(total, cfg["questions_per_page"])
    if mode == "reference":
        cfg["questions_per_page"] = REFERENCE_QUESTIONS_PER_SECTION
    return {
        "total_questions": total,
        "options_per_question": options,
        "columns_count": cols,
        "bubble_radius_mm": radius,
        **cfg,
    }


def _content_boxes(cfg: dict[str, Any]) -> dict[str, float]:
    top = PAGE_H_MM - cfg["margin_top_mm"]
    bottom = cfg["margin_bottom_mm"]
    left = cfg["margin_left_mm"]
    right = PAGE_W_MM - cfg["margin_right_mm"]
    header_top = top
    # Dynamic header block: title + meta + divider spacing.
    header_h = max(float(cfg["header_h_mm"]), 18.0)
    header_bottom = header_top - header_h
    # Student block rows: name, hall+reg, class/group, institution (instructions use their own zone).
    required_student_h = (STUDENT_FIRST_ROW_OFFSET_MM + (3 * STUDENT_ROW_H_MM)
                          + STUDENT_FIELD_BOTTOM_OFFSET_MM + 2.0)
    student_h = max(float(cfg["student_h_mm"]), required_student_h)
    student_bottom = header_bottom - student_h
    # Dedicated instructions strip below student info (separate row/zone)
    instr_h = max(float(cfg["instructions_h_mm"]), 8.0)
    instr_bottom = student_bottom - instr_h
    question_top = instr_bottom
    question_bottom = bottom + max(float(cfg["footer_h_mm"]), 10.0)
    return {
        "left": left, "right": right, "top": top, "bottom": bottom,
        "header_top": header_top, "header_bottom": header_bottom,
        "student_bottom": student_bottom, "instructions_bottom": instr_bottom,
        "question_top": question_top, "question_bottom": question_bottom,
        "question_area_h_mm": question_top - question_bottom,
        "question_area_w_mm": right - left,
        "header_h_mm": header_h, "student_h_mm": student_h, "instructions_h_mm": instr_h,
    }


def _page_count(total_questions: int, questions_per_page: int) -> int:
    return max(1, ceil(total_questions / max(1, questions_per_page)))


def _compute_reference_layout(version: dict[str, Any], cfg: dict[str, Any], boxes: dict[str, float]) -> dict[str, Any]:
    total = int(cfg["total_questions"])
    pages = max(1, ceil(total / REFERENCE_QUESTIONS_PER_SECTION))
    box_left = (PAGE_W_MM - REFERENCE_GRID_WIDTH_MM) / 2.0
    box_right = box_left + REFERENCE_GRID_WIDTH_MM
    available_h = boxes["question_top"] - boxes["question_bottom"]
    if REFERENCE_GRID_HEIGHT_MM > available_h + 1e-9:
        raise ValueError("Reference grid does not fit the A4 question area")
    grid_top = boxes["question_top"] - ((available_h - REFERENCE_GRID_HEIGHT_MM) / 2.0)
    grid_bottom = grid_top - REFERENCE_GRID_HEIGHT_MM
    first_row_y = grid_top - REFERENCE_TOP_PAD_MM
    row_centers = [round(first_row_y - i * REFERENCE_ROW_PITCH_MM, 4) for i in range(REFERENCE_ROWS_PER_COLUMN[0])]
    option_offsets = [
        REFERENCE_NUMBER_STRIP_WIDTH_MM + REFERENCE_BUBBLE_RADIUS_MM + REFERENCE_SIDE_GAP_MM + i * REFERENCE_OPTION_PITCH_MM
        for i in range(4)
    ]
    panels = []
    for col in range(4):
        left = box_left + col * (REFERENCE_PANEL_WIDTH_MM + REFERENCE_PANEL_GAP_MM)
        panels.append({
            "column": col + 1,
            "left": round(left, 4),
            "right": round(left + REFERENCE_PANEL_WIDTH_MM, 4),
            "top": round(grid_top, 4),
            "bottom": round(grid_bottom, 4),
            "question_number_right": round(left + REFERENCE_NUMBER_STRIP_WIDTH_MM, 4),
            "rows": REFERENCE_ROWS_PER_COLUMN[col],
        })

    positions: list[dict[str, Any]] = []
    page_layouts: list[dict[str, Any]] = []
    for page_index in range(pages):
        start_q = page_index * REFERENCE_QUESTIONS_PER_SECTION + 1
        end_q = min(total, (page_index + 1) * REFERENCE_QUESTIONS_PER_SECTION)
        page_positions: list[dict[str, Any]] = []
        for q in range(start_q, end_q + 1):
            local = q - start_q
            col = 0
            row = local
            for candidate_col, capacity in enumerate(REFERENCE_ROWS_PER_COLUMN):
                if row < capacity:
                    col = candidate_col
                    break
                row -= capacity
            panel = panels[col]
            y = row_centers[row]
            for option_index in range(4):
                page_positions.append({
                    "page": page_index + 1,
                    "question": q,
                    "option_index": option_index,
                    "option_label": chr(ord("A") + option_index),
                    "x_mm": round(panel["left"] + option_offsets[option_index], 4),
                    "y_mm": round(y, 4),
                    "r_mm": round(REFERENCE_BUBBLE_RADIUS_MM, 4),
                    "question_label_x_mm": round((panel["left"] + panel["question_number_right"]) / 2.0, 4),
                })
        positions.extend(page_positions)
        page_layouts.append({
            "page_number": page_index + 1,
            "question_start": start_q,
            "question_end": end_q,
            "positions_count": len(page_positions),
        })

    right_edge_clearance = (
        panels[-1]["right"]
        - (panels[-1]["left"] + option_offsets[-1] + REFERENCE_BUBBLE_RADIUS_MM)
    )
    metrics = {
        "pages": pages,
        "questions_per_page": REFERENCE_QUESTIONS_PER_SECTION,
        "rows_per_col": REFERENCE_ROWS_PER_COLUMN[0],
        "bubble_diameter_mm": round(REFERENCE_BUBBLE_RADIUS_MM * 2.0, 3),
        "min_row_pitch_mm": round((2 * REFERENCE_BUBBLE_RADIUS_MM) + max(MIN_VERTICAL_GAP_MM, cfg["row_gap_mm"]), 3),
        "available_row_pitch_mm": round(REFERENCE_ROW_PITCH_MM, 3),
        "min_option_pitch_mm": round((2 * REFERENCE_BUBBLE_RADIUS_MM) + max(MIN_HORIZONTAL_GAP_MM, cfg["horizontal_gap_mm"]), 3),
        "actual_option_pitch_mm": round(REFERENCE_OPTION_PITCH_MM, 3),
        "required_option_width_mm": round(REFERENCE_PANEL_WIDTH_MM, 3),
        "available_col_width_mm": round(REFERENCE_PANEL_WIDTH_MM, 3),
        "right_safe_mm": round(REFERENCE_SIDE_GAP_MM, 3),
        "right_edge_clearance_mm": round(right_edge_clearance, 3),
        "fits_vertically": True,
        "fits_horizontally": True,
        "fits": True,
    }

    reg_mark_size = 5.0
    footer_text_y_mm = cfg["margin_bottom_mm"] + (reg_mark_size / 2) + FOOTER_REG_CENTER_BASELINE_OFFSET_MM
    footer_left_x_mm = cfg["margin_left_mm"] + reg_mark_size + FOOTER_TEXT_CLEARANCE_MM
    footer_right_x_mm = PAGE_W_MM - cfg["margin_right_mm"] - reg_mark_size - FOOTER_TEXT_CLEARANCE_MM
    footer_safe_top_mm = cfg["margin_bottom_mm"] + reg_mark_size + FOOTER_TEXT_CLEARANCE_MM
    reg_marks = [
        {"name": "tl", "x_mm": cfg["margin_left_mm"], "y_mm": PAGE_H_MM - cfg["margin_top_mm"] - reg_mark_size, "size_mm": reg_mark_size},
        {"name": "tr", "x_mm": PAGE_W_MM - cfg["margin_right_mm"] - reg_mark_size, "y_mm": PAGE_H_MM - cfg["margin_top_mm"] - reg_mark_size, "size_mm": reg_mark_size},
        {"name": "bl", "x_mm": cfg["margin_left_mm"], "y_mm": cfg["margin_bottom_mm"], "size_mm": reg_mark_size},
        {"name": "br", "x_mm": PAGE_W_MM - cfg["margin_right_mm"] - reg_mark_size, "y_mm": cfg["margin_bottom_mm"], "size_mm": reg_mark_size},
    ]
    zones = {
        "header": {"top": boxes["header_top"], "bottom": boxes["header_bottom"], "left": boxes["left"], "right": boxes["right"]},
        "student_info": {"top": boxes["header_bottom"], "bottom": boxes["student_bottom"], "left": boxes["left"], "right": boxes["right"]},
        "instructions": {"top": boxes["student_bottom"], "bottom": boxes["instructions_bottom"], "left": boxes["left"], "right": boxes["right"]},
        "question_grid": {"top": boxes["question_top"], "bottom": boxes["question_bottom"], "left": boxes["left"], "right": boxes["right"]},
        "reference_grid": {"top": grid_top, "bottom": grid_bottom, "left": box_left, "right": box_right},
        "footer": {"top": boxes["question_bottom"], "bottom": boxes["bottom"], "left": boxes["left"], "right": boxes["right"]},
    }
    collisions = []
    if grid_top > boxes["question_top"] + 0.01 or grid_bottom < boxes["question_bottom"] - 0.01:
        collisions.append({"type": "reference_grid_overflow"})

    return {
        "schema_version": 5,
        "collisions": collisions,
        "layout_mode": "reference",
        "page": {"size": "A4", "orientation": "portrait", "width_mm": PAGE_W_MM, "height_mm": PAGE_H_MM},
        "margins_mm": {k: cfg[k] for k in ["margin_top_mm", "margin_bottom_mm", "margin_left_mm", "margin_right_mm"]},
        "regions_mm": {
            **{k: round(boxes.get(k, 0.0), 3) for k in ["header_top", "header_bottom", "student_bottom", "instructions_bottom", "question_top", "question_bottom", "question_area_h_mm", "question_area_w_mm", "left", "right", "top", "bottom", "header_h_mm", "student_h_mm", "instructions_h_mm"]},
            "reference_grid_top": round(grid_top, 3),
            "reference_grid_bottom": round(grid_bottom, 3),
        },
        "zones_mm": {
            k: {side: round(value, 3) for side, value in zone.items()}
            for k, zone in zones.items()
        },
        "column_right_safe_mm": round(REFERENCE_SIDE_GAP_MM, 3),
        "border_line_width_mm": BORDER_LINE_WIDTH_MM,
        "min_bubble_to_line_clearance_mm": MIN_BUBBLE_TO_LINE_CLEARANCE_MM,
        "config": {
            "total_questions": total,
            "options_per_question": 4,
            "columns_count": 4,
            "bubble_radius_mm": round(REFERENCE_BUBBLE_RADIUS_MM, 4),
            "column_gap_mm": round(REFERENCE_PANEL_GAP_MM, 4),
            "row_gap_mm": round(REFERENCE_ROW_PITCH_MM - (2 * REFERENCE_BUBBLE_RADIUS_MM), 4),
            "horizontal_gap_mm": round(REFERENCE_OPTION_PITCH_MM - (2 * REFERENCE_BUBBLE_RADIUS_MM), 4),
            "column_right_safe_mm": round(REFERENCE_SIDE_GAP_MM, 4),
            "questions_per_page": REFERENCE_QUESTIONS_PER_SECTION,
            "rows_per_col": REFERENCE_ROWS_PER_COLUMN[0],
        },
        "metrics": metrics,
        "registration_marks": reg_marks,
        "registration_mark_size_mm": reg_mark_size,
        "footer_text_y_mm": round(footer_text_y_mm, 3),
        "footer_left_x_mm": round(footer_left_x_mm, 3),
        "footer_right_x_mm": round(footer_right_x_mm, 3),
        "footer_safe_top_mm": round(footer_safe_top_mm, 3),
        "pages": page_layouts,
        "positions": positions,
        "option_labels_inside_bubbles": True,
        "print_qr": False,
        "reference": {
            "enabled": True,
            "sample": {"file": "sample/50.JPG", "width_px": 500, "height_px": 438, "grid_bounds_px": {"left": 4, "top": 21, "right": 490, "bottom": 431}},
            "mm_per_pixel": round(REFERENCE_PIXEL_SCALE_MM, 6),
            "grid_mm": {"left": round(box_left, 4), "right": round(box_right, 4), "top": round(grid_top, 4), "bottom": round(grid_bottom, 4), "width": round(REFERENCE_GRID_WIDTH_MM, 4), "height": round(REFERENCE_GRID_HEIGHT_MM, 4)},
            "panels_mm": panels,
            "row_centers_mm": row_centers,
            "option_offsets_mm": [round(value, 4) for value in option_offsets],
            "rows_per_column": list(REFERENCE_ROWS_PER_COLUMN),
            "bubble_radius_mm": round(REFERENCE_BUBBLE_RADIUS_MM, 4),
            "row_pitch_mm": round(REFERENCE_ROW_PITCH_MM, 4),
            "option_pitch_mm": round(REFERENCE_OPTION_PITCH_MM, 4),
        },
    }


def compute_layout(version: dict[str, Any], *, allow_multi_page: bool = True, _suggest: bool = True) -> dict[str, Any]:
    cfg = normalize_layout_config(version)
    total = cfg["total_questions"]
    options = cfg["options_per_question"]
    cols = cfg["columns_count"]
    radius = cfg["bubble_radius_mm"]
    mode = cfg["layout_mode"]

    if cols < 1 or cols > 6:
        raise ValueError("columns_count must be between 1 and 6")
    if not (2 <= options <= 6):
        raise ValueError("options_per_question must be between 2 and 6")
    if not (20 <= total <= 200):
        raise ValueError("total_questions must be between 20 and 200")
    if radius < MIN_BUBBLE_RADIUS_MM or radius > MAX_BUBBLE_RADIUS_MM:
        raise ValueError(f"bubble_radius_mm must be between {MIN_BUBBLE_RADIUS_MM} and {MAX_BUBBLE_RADIUS_MM}")
    if mode == "reference" and (cols != 4 or options != 4):
        raise ValueError("Reference layout requires 4 columns and 4 options per question")

    boxes = _content_boxes(cfg)
    if mode == "reference":
        return _compute_reference_layout(version, cfg, boxes)
    qpp = cfg["questions_per_page"]

    def eval_for(qpp_local: int) -> dict[str, Any]:
        pages_local = _page_count(total, qpp_local)
        rows_per_col = ceil(qpp_local / cols)
        bubble_d = radius * 2
        min_row_pitch = bubble_d + max(MIN_VERTICAL_GAP_MM, cfg["row_gap_mm"])
        min_option_pitch = bubble_d + max(MIN_HORIZONTAL_GAP_MM, cfg["horizontal_gap_mm"])
        # Reserve option-label header row + top/bottom bubble radii in question area.
        usable_question_h = max(0.0, boxes["question_area_h_mm"] - OPTION_LABEL_H_MM - (2 * radius))
        available_row_pitch = usable_question_h / max(rows_per_col - 1, 1) if rows_per_col > 1 else usable_question_h
        col_w = (boxes["question_area_w_mm"] - cfg["column_gap_mm"] * (cols - 1)) / cols
        # enforce at least minimum bubble-outline-to-line clearance + line half-width
        min_right_safe_mm = MIN_BUBBLE_TO_LINE_CLEARANCE_MM + (BORDER_LINE_WIDTH_MM / 2)
        right_safe_mm = max(min_right_safe_mm, float(cfg.get("column_right_safe_mm", COLUMN_RIGHT_SAFE_MM)))
        required_option_width = QUESTION_LABEL_W_MM + (options - 1) * min_option_pitch + bubble_d + right_safe_mm
        available_option_span_mm = max(0.0, col_w - QUESTION_LABEL_W_MM - bubble_d - right_safe_mm)
        actual_option_pitch_mm = (available_option_span_mm / max(options - 1, 1)) if options > 1 else 0.0
        ok_v = available_row_pitch + 1e-9 >= min_row_pitch
        ok_h = col_w + 1e-9 >= required_option_width and actual_option_pitch_mm + 1e-9 >= min_option_pitch
        # clearance from last bubble outline to column right edge / separator reference
        right_edge_clearance_mm = col_w - (QUESTION_LABEL_W_MM + (options - 1) * actual_option_pitch_mm + bubble_d)
        return {
            "pages": pages_local,
            "questions_per_page": qpp_local,
            "rows_per_col": rows_per_col,
            "bubble_diameter_mm": round(bubble_d, 3),
            "min_row_pitch_mm": round(min_row_pitch, 3),
            "available_row_pitch_mm": round(available_row_pitch, 3),
            "min_option_pitch_mm": round(min_option_pitch, 3),
            "actual_option_pitch_mm": round(actual_option_pitch_mm, 3),
            "required_option_width_mm": round(required_option_width, 3),
            "available_col_width_mm": round(col_w, 3),
            "right_safe_mm": round(right_safe_mm, 3),
            "right_edge_clearance_mm": round(right_edge_clearance_mm, 3),
            "fits_vertically": ok_v,
            "fits_horizontally": ok_h,
            "fits": ok_v and ok_h,
        }

    metrics = eval_for(qpp)
    requested_metrics = dict(metrics)
    requested_mode = mode

    def _best_fit_qpp():
        lo, hi, best_local = 1, total, None
        while lo <= hi:
            mid = (lo + hi) // 2
            m = eval_for(mid)
            if m["fits"]:
                best_local = mid
                lo = mid + 1
            else:
                hi = mid - 1
        return best_local

    auto_multipage = None
    if not requested_metrics["fits"] and allow_multi_page and mode != "multi_page":
        best = _best_fit_qpp()
        if best:
            auto_multipage = eval_for(best)

    suggestions = []
    if not requested_metrics["fits"] and _suggest:
        # Ultra-compact first for dense layouts (supports single-page high question counts).
        uc_cfg = dict(version)
        uc_cfg["layout_mode"] = "ultra_compact"
        uc_cfg.setdefault("layout_json", {})
        uc_cfg["layout_json"] = {**(version.get("layout_json") or {}), "layout_mode": "ultra_compact"}
        for r_try in ([radius] + [x for x in (2.5, 2.2, 2.0, 1.8, 1.6, 1.5) if x < radius]):
            trial = dict(uc_cfg)
            trial["bubble_radius_mm"] = r_try
            try:
                uc = compute_layout(trial, allow_multi_page=False, _suggest=False)
                if uc["metrics"]["fits"]:
                    suggestions.append({"type": "ultra_compact_layout", "message": f"Use Ultra-compact layout (single A4 page) with bubble radius {r_try} mm.", "layout_mode": "ultra_compact", "bubble_radius_mm": r_try})
                    break
            except Exception:
                pass
        compact_cfg = dict(version)
        compact_cfg["layout_mode"] = "compact"
        compact_cfg.setdefault("layout_json", {})
        compact_cfg["layout_json"] = {**(version.get("layout_json") or {}), "layout_mode": "compact"}
        try:
            compact = compute_layout(compact_cfg, allow_multi_page=False, _suggest=False)
            if compact["metrics"]["fits"]:
                suggestions.append({"type": "compact_layout", "message": "Use Compact layout (optimized margins/header spacing).", "layout_mode": "compact", "bubble_radius_mm": radius})
        except Exception:
            pass
        for r_try in (2.8, 2.5, 2.2, 2.0, 1.8):
            if r_try >= radius:
                continue
            trial = dict(version)
            trial["bubble_radius_mm"] = r_try
            try:
                m2 = compute_layout(trial, allow_multi_page=False, _suggest=False)
                if m2["metrics"]["fits"]:
                    suggestions.append({"type": "bubble_radius", "message": f"Reduce bubble radius to {r_try} mm.", "bubble_radius_mm": r_try, "layout_mode": requested_mode})
                    break
            except Exception:
                pass
        if auto_multipage:
            suggestions.append({"type": "multi_page", "message": f"Split into {auto_multipage['pages']} page(s) ({auto_multipage['questions_per_page']} questions/page).", "layout_mode": "multi_page", "questions_per_page": auto_multipage["questions_per_page"], "pages": auto_multipage["pages"]})

    # If explicitly multi_page, auto-fit qpp down to a safe value.
    if mode == "multi_page" and not metrics["fits"] and allow_multi_page:
        best = _best_fit_qpp()
        if best:
            qpp = best
            cfg["questions_per_page"] = qpp
            metrics = eval_for(qpp)

    # Never force an unsafe single-page layout.
    if not metrics["fits"] and allow_multi_page and mode != "multi_page" and auto_multipage:
        qpp = int(auto_multipage["questions_per_page"])
        cfg["questions_per_page"] = qpp
        metrics = eval_for(qpp)
        mode = "multi_page"

    positions = []
    page_layouts = []
    collisions = []
    if metrics["fits"]:
        qpp = metrics["questions_per_page"]
        pages = metrics["pages"]
        rows_per_col = metrics["rows_per_col"]
        col_w = (boxes["question_area_w_mm"] - cfg["column_gap_mm"] * (cols - 1)) / cols
        # enforce at least minimum bubble-outline-to-line clearance + line half-width
        min_right_safe_mm = MIN_BUBBLE_TO_LINE_CLEARANCE_MM + (BORDER_LINE_WIDTH_MM / 2)
        right_safe_mm = max(min_right_safe_mm, float(cfg.get("column_right_safe_mm", COLUMN_RIGHT_SAFE_MM)))
        available_option_span_mm = col_w - QUESTION_LABEL_W_MM - (radius * 2) - right_safe_mm
        option_pitch = available_option_span_mm / max(options - 1, 1)
        row_pitch = metrics["available_row_pitch_mm"]
        used_h = (rows_per_col - 1) * row_pitch
        # Place first row so option labels sit inside question zone, then center vertically.
        total_h = OPTION_LABEL_H_MM + (2 * radius) + used_h
        extra = max(0.0, boxes["question_area_h_mm"] - total_h)
        y_start = boxes["question_top"] - OPTION_LABEL_H_MM - radius - (extra / 2)
        for p in range(pages):
            start_q = p * qpp + 1
            end_q = min(total, (p + 1) * qpp)
            page_positions = []
            for q in range(start_q, end_q + 1):
                local = q - start_q
                col = local // rows_per_col
                row = local % rows_per_col
                x0 = boxes["left"] + col * (col_w + cfg["column_gap_mm"]) + QUESTION_LABEL_W_MM + radius
                y = y_start - row * row_pitch
                # clamp to zone to avoid floating-point spill
                min_y = boxes["question_bottom"] + radius
                max_y = boxes["question_top"] - radius
                yy = min(max(y, min_y), max_y)
                for oi in range(options):
                    page_positions.append({
                        "page": p + 1,
                        "question": q,
                        "option_index": oi,
                        "option_label": chr(ord("A") + oi),
                        "x_mm": round(x0 + oi * option_pitch, 4),
                        "y_mm": round(yy, 4),
                        "r_mm": round(radius, 4),
                    })
            positions.extend(page_positions)
            page_layouts.append({"page_number": p + 1, "question_start": start_q, "question_end": end_q, "positions_count": len(page_positions)})

    reg_mark_size = 5.0
    # Footer text sits beside the bottom registration marks, not above them.
    footer_text_y_mm = (cfg["margin_bottom_mm"]
                        + (reg_mark_size / 2)
                        + FOOTER_REG_CENTER_BASELINE_OFFSET_MM)
    footer_left_x_mm = cfg["margin_left_mm"] + reg_mark_size + FOOTER_TEXT_CLEARANCE_MM
    footer_right_x_mm = (PAGE_W_MM - cfg["margin_right_mm"]
                         - reg_mark_size - FOOTER_TEXT_CLEARANCE_MM)
    footer_safe_top_mm = cfg["margin_bottom_mm"] + reg_mark_size + FOOTER_TEXT_CLEARANCE_MM
    reg_marks = [
        {"name": "tl", "x_mm": cfg["margin_left_mm"], "y_mm": PAGE_H_MM - cfg["margin_top_mm"] - reg_mark_size, "size_mm": reg_mark_size},
        {"name": "tr", "x_mm": PAGE_W_MM - cfg["margin_right_mm"] - reg_mark_size, "y_mm": PAGE_H_MM - cfg["margin_top_mm"] - reg_mark_size, "size_mm": reg_mark_size},
        {"name": "bl", "x_mm": cfg["margin_left_mm"], "y_mm": cfg["margin_bottom_mm"], "size_mm": reg_mark_size},
        {"name": "br", "x_mm": PAGE_W_MM - cfg["margin_right_mm"] - reg_mark_size, "y_mm": cfg["margin_bottom_mm"], "size_mm": reg_mark_size},
    ]

    zones = {
        "header": {"top": boxes["header_top"], "bottom": boxes["header_bottom"], "left": boxes["left"], "right": boxes["right"]},
        "student_info": {"top": boxes["header_bottom"], "bottom": boxes["student_bottom"], "left": boxes["left"], "right": boxes["right"]},
        "instructions": {"top": boxes["student_bottom"], "bottom": boxes["instructions_bottom"], "left": boxes["left"], "right": boxes["right"]},
        "question_grid": {"top": boxes["question_top"], "bottom": boxes["question_bottom"], "left": boxes["left"], "right": boxes["right"]},
        "footer": {"top": boxes["question_bottom"], "bottom": boxes["bottom"], "left": boxes["left"], "right": boxes["right"]},
    }
    # zone collision checks (text/zone boundaries)
    if zones["instructions"]["bottom"] > zones["question_grid"]["top"] + 0.01:
        collisions.append({"type": "zone_overlap", "a": "instructions", "b": "question_grid", "overlap_mm": round(zones["instructions"]["bottom"] - zones["question_grid"]["top"], 3)})
    if zones["question_grid"]["bottom"] < zones["footer"]["top"] - 0.01:
        collisions.append({"type": "zone_overlap", "a": "question_grid", "b": "footer", "overlap_mm": round(zones["footer"]["top"] - zones["question_grid"]["bottom"], 3)})
    if not metrics["fits"]:
        collisions.append({"type": "layout_overflow", "fits_vertically": metrics.get("fits_vertically"), "fits_horizontally": metrics.get("fits_horizontally")})

    layout = {
        "schema_version": 4,
        "collisions": collisions,
        "layout_mode": mode,
        "page": {"size": "A4", "orientation": "portrait", "width_mm": PAGE_W_MM, "height_mm": PAGE_H_MM},
        "margins_mm": {k: cfg[k] for k in ["margin_top_mm","margin_bottom_mm","margin_left_mm","margin_right_mm"]},
        "regions_mm": {k: round(boxes.get(k, 0.0), 3) for k in ["header_top","header_bottom","student_bottom","instructions_bottom","question_top","question_bottom","question_area_h_mm","question_area_w_mm","left","right","top","bottom","header_h_mm","student_h_mm","instructions_h_mm"]},
        "zones_mm": {
            "header": {"top": round(zones["header"]["top"],3), "bottom": round(zones["header"]["bottom"],3), "left": round(zones["header"]["left"],3), "right": round(zones["header"]["right"],3)},
            "student_info": {"top": round(zones["student_info"]["top"],3), "bottom": round(zones["student_info"]["bottom"],3), "left": round(zones["student_info"]["left"],3), "right": round(zones["student_info"]["right"],3)},
            "instructions": {"top": round(zones["instructions"]["top"],3), "bottom": round(zones["instructions"]["bottom"],3), "left": round(zones["instructions"]["left"],3), "right": round(zones["instructions"]["right"],3)},
            "question_grid": {"top": round(zones["question_grid"]["top"],3), "bottom": round(zones["question_grid"]["bottom"],3), "left": round(zones["question_grid"]["left"],3), "right": round(zones["question_grid"]["right"],3)},
            "footer": {"top": round(zones["footer"]["top"],3), "bottom": round(zones["footer"]["bottom"],3), "left": round(zones["footer"]["left"],3), "right": round(zones["footer"]["right"],3)},
        },
        "column_right_safe_mm": round(cfg.get("column_right_safe_mm", COLUMN_RIGHT_SAFE_MM), 3),
        "border_line_width_mm": BORDER_LINE_WIDTH_MM,
        "min_bubble_to_line_clearance_mm": MIN_BUBBLE_TO_LINE_CLEARANCE_MM,
        "config": {
            "total_questions": total, "options_per_question": options, "columns_count": cols, "bubble_radius_mm": radius,
            "column_gap_mm": cfg["column_gap_mm"], "row_gap_mm": cfg["row_gap_mm"], "horizontal_gap_mm": cfg["horizontal_gap_mm"],
            "column_right_safe_mm": cfg.get("column_right_safe_mm", COLUMN_RIGHT_SAFE_MM),
            "questions_per_page": metrics["questions_per_page"], "rows_per_col": metrics["rows_per_col"],
        },
        "metrics": metrics,
        "registration_marks": reg_marks,
        "registration_mark_size_mm": reg_mark_size,
        "footer_text_y_mm": round(footer_text_y_mm,3),
        "footer_left_x_mm": round(footer_left_x_mm,3),
        "footer_right_x_mm": round(footer_right_x_mm,3),
        "footer_safe_top_mm": round(footer_safe_top_mm,3),
        "pages": page_layouts,
        "positions": positions,
    }
    return layout


def validate_layout(version: dict[str, Any]) -> dict[str, Any]:
    layout = compute_layout(version, allow_multi_page=True)
    m = layout["metrics"]
    if m["fits"]:
        return layout
    suggestions = layout.get("suggestions") or []
    suggestion_text = " ".join(s["message"] for s in suggestions[:2]) if suggestions else "Try Compact layout, smaller bubble radius, or multi-page layout."
    raise ValueError(
        "Layout does not fit A4. "
        f"Question area: {layout['regions_mm']['question_area_w_mm']:.1f}x{layout['regions_mm']['question_area_h_mm']:.1f}mm. "
        f"Rows/col: {m['rows_per_col']}. "
        f"Required row pitch: {m['min_row_pitch_mm']:.2f}mm, available: {m['available_row_pitch_mm']:.2f}mm. "
        f"Required option width: {m['required_option_width_mm']:.2f}mm, available column width: {m['available_col_width_mm']:.2f}mm. "
        f"{suggestion_text}"
    )


def bubble_positions_mm(total_questions: int, options: int, columns: int, bubble_radius_mm: float, layout_json: dict[str, Any] | None = None):
    """Compatibility wrapper. If stored layout_json has positions, use them."""
    if layout_json and isinstance(layout_json, dict) and layout_json.get("positions"):
        return [p for p in layout_json["positions"] if int(p.get("page", 1)) == 1]
    layout = compute_layout({
        "total_questions": total_questions,
        "options_per_question": options,
        "columns_count": columns,
        "bubble_radius_mm": bubble_radius_mm,
        "layout_json": {"layout_mode": "standard"},
    }, allow_multi_page=True)
    if not layout["metrics"]["fits"]:
        layout = compute_layout({
            "total_questions": total_questions,
            "options_per_question": options,
            "columns_count": columns,
            "bubble_radius_mm": bubble_radius_mm,
            "layout_json": {"layout_mode": "compact"},
        }, allow_multi_page=True)
    return [p for p in layout.get("positions", []) if int(p.get("page", 1)) == 1]

