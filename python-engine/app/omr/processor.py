from __future__ import annotations
from pathlib import Path
from typing import Any
import cv2
import numpy as np
from app.services.calibration import DEFAULT_THRESHOLDS

try:
    import zxingcpp
except Exception:  # pragma: no cover
    zxingcpp = None


def load_image(path: Path) -> np.ndarray:
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Unable to read image: {path}")
    return img


def preprocess(gray: np.ndarray) -> np.ndarray:
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    _, th = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    return th


def find_registration_marks(binary_inv: np.ndarray) -> list[tuple[int, int]]:
    contours, _ = cv2.findContours(binary_inv, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    h, w = binary_inv.shape[:2]
    candidates = []
    for c in contours:
        x, y, cw, ch = cv2.boundingRect(c)
        area = cw * ch
        if area < 100 or area > (h * w * 0.02):
            continue
        ar = cw / max(ch, 1)
        if ar < 0.7 or ar > 1.3:
            continue
        fill = cv2.contourArea(c) / max(area, 1)
        if fill < 0.6:
            continue
        cx, cy = x + cw // 2, y + ch // 2
        dmin = min((cx**2 + cy**2), ((w-cx)**2 + cy**2), (cx**2 + (h-cy)**2), ((w-cx)**2 + (h-cy)**2))
        candidates.append((dmin, (cx, cy), (cw, ch)))
    candidates.sort(key=lambda t: t[0])
    points = [pt for _, pt, _ in candidates[:20]]
    if len(points) < 4:
        return []
    corners = {
        "tl": min(points, key=lambda p: p[0]+p[1]),
        "tr": min(points, key=lambda p: (w-p[0])+p[1]),
        "bl": min(points, key=lambda p: p[0]+(h-p[1])),
        "br": min(points, key=lambda p: (w-p[0])+(h-p[1])),
    }
    return [corners["tl"], corners["tr"], corners["br"], corners["bl"]]


def warp_to_a4(img: np.ndarray, marks: list[tuple[int, int]]) -> tuple[np.ndarray, bool]:
    tw, th = 1654, 2339
    if len(marks) == 4:
        src = np.array(marks, dtype=np.float32)
        dst = np.array([[60,60],[tw-60,60],[tw-60,th-60],[60,th-60]], dtype=np.float32)
        m = cv2.getPerspectiveTransform(src, dst)
        warped = cv2.warpPerspective(img, m, (tw, th))
        return warped, True
    resized = cv2.resize(img, (tw, th), interpolation=cv2.INTER_AREA)
    return resized, False


def detect_qr_text(img: np.ndarray) -> str | None:
    if zxingcpp is not None:
        try:
            results = zxingcpp.read_barcodes(img)
            for r in results:
                txt = getattr(r, "text", None)
                if txt:
                    return str(txt).strip()
        except Exception:
            pass
    detector = cv2.QRCodeDetector()
    data, points, _ = detector.detectAndDecode(img)
    if data:
        return data.strip()
    return None


def _parse_qr_payload(qr: str | None) -> tuple[str | None, int | None]:
    if not qr:
        return None, None
    raw = qr.strip()
    if "|p" in raw:
        base, p = raw.rsplit("|p", 1)
        try:
            page_s = p.split("/", 1)[0]
            return base.strip() or None, int(page_s)
        except Exception:
            return base.strip() or None, None
    return raw, None


def analyze_page(image_path: Path, output_dir: Path, layout: dict[str, Any] | None = None, thresholds: dict[str, float] | None = None, expect_qr: bool = True) -> dict[str, Any]:

    output_dir.mkdir(parents=True, exist_ok=True)
    img = load_image(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    binary_inv = preprocess(gray)
    marks = find_registration_marks(binary_inv)
    warped, aligned = warp_to_a4(img, marks)
    qr = detect_qr_text(warped)
    sheet_code, qr_page = _parse_qr_payload(qr)
    blur_score = float(cv2.Laplacian(cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())
    status = "processed"
    error = None
    if blur_score < 40:
        status = "needs_review"
        error = "Low sharpness/blur detected"
    if not qr and expect_qr:
        if status == "processed":
            status = "needs_review"
        error = (error + "; " if error else "") + "QR code not detected"

    responses = detect_bubbles(warped, layout, thresholds=thresholds, page_number=qr_page) if layout else []
    out_path = output_dir / f"{image_path.stem}_processed.png"
    cv2.imwrite(str(out_path), warped)
    return {
        "status": status,
        "aligned": aligned,
        "marks_found": len(marks),
        "qr_text": sheet_code,
        "qr_page": qr_page,
        "blur_score": blur_score,
        "processed_path": str(out_path),
        "error_message": error,
        "responses": responses,
    }


def _mm_to_px(x_mm: float, y_mm: float, page_w_mm: float = 210.0, page_h_mm: float = 297.0, img_w: int = 1654, img_h: int = 2339) -> tuple[int,int]:
    x = int(round((x_mm / page_w_mm) * img_w))
    y = int(round(((page_h_mm - y_mm) / page_h_mm) * img_h))
    return x, y


def detect_bubbles(warped_bgr: np.ndarray, layout: dict[str, Any], thresholds: dict[str, float] | None = None, page_number: int | None = None) -> list[dict[str, Any]]:
    gray = cv2.cvtColor(warped_bgr, cv2.COLOR_BGR2GRAY)
    th = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 35, 10)
    kernel = np.ones((3,3), np.uint8)
    th = cv2.morphologyEx(th, cv2.MORPH_OPEN, kernel, iterations=1)

    layout_json = layout.get("layout_json") or {}
    labels_inside = bool(layout_json.get("option_labels_inside_bubbles")) if isinstance(layout_json, dict) else False
    positions = layout_json.get("positions") if isinstance(layout_json, dict) else None
    if positions:

        page_no = page_number or 1
        bubbles = [p for p in positions if int(p.get("page", 1)) == int(page_no)]
        # if QR page missing but only one page exists, use it
        if not bubbles and len(layout_json.get("pages", [])) == 1:
            bubbles = positions
    else:
        # legacy fallback
        total_questions = int(layout.get("total_questions", 0))
        options = int(layout.get("options_per_question", 4))
        cols = int(layout.get("columns_count", 2))
        r_mm = float(layout.get("bubble_radius_mm", 3.0))
        from app.services.template_geometry import bubble_positions_mm
        bubbles = bubble_positions_mm(total_questions, options, cols, r_mm, layout_json=layout_json)
    if not bubbles:
        return []

    r_mm = float(bubbles[0].get("r_mm", layout.get("bubble_radius_mm", 3.0)))
    by_q: dict[int, list[dict[str, Any]]] = {}
    for b in bubbles:
        cx, cy = _mm_to_px(float(b["x_mm"]), float(b["y_mm"]))
        r_px = max(6, int(round((r_mm / 210.0) * warped_bgr.shape[1] * 0.95)))
        x1,y1 = max(0,cx-r_px), max(0,cy-r_px)
        x2,y2 = min(th.shape[1],cx+r_px), min(th.shape[0],cy+r_px)
        roi = th[y1:y2, x1:x2]
        if roi.size == 0:
            fill = 0.0
        else:
            yy, xx = np.ogrid[:roi.shape[0], :roi.shape[1]]
            dist2 = (xx - (roi.shape[1]/2))**2 + (yy - (roi.shape[0]/2))**2
            outer2 = (min(roi.shape[:2])/2*0.85)**2
            inner2 = (min(roi.shape[:2])/2*0.50)**2 if labels_inside else 0
            mask = (dist2 <= outer2) & (dist2 >= inner2)
            vals = roi[mask]

            fill = float((vals > 0).mean()) if vals.size else 0.0
        by_q.setdefault(int(b["question"]), []).append({"label": b["option_label"], "fill": fill})

    results = []
    threshold_values = thresholds or DEFAULT_THRESHOLDS
    filled_thr = float(threshold_values.get("filled_thr", DEFAULT_THRESHOLDS["filled_thr"]))
    second_thr = float(threshold_values.get("second_thr", DEFAULT_THRESHOLDS["second_thr"]))
    for qnum in sorted(by_q.keys()):
        opts = by_q[qnum]
        opts_sorted = sorted(opts, key=lambda x: x["fill"], reverse=True)
        top = opts_sorted[0]
        second = opts_sorted[1] if len(opts_sorted) > 1 else {"fill": 0.0, "label": None}
        is_multiple = top["fill"] >= filled_thr and second["fill"] >= second_thr
        is_blank = top["fill"] < filled_thr
        selected = None if (is_blank or is_multiple) else top["label"]
        confidence = max(0.0, min(1.0, float(top["fill"])))
        results.append({
            "question_number": qnum,
            "selected_option": selected,
            "confidence": confidence,
            "is_multiple": bool(is_multiple),
            "is_blank": bool(is_blank),
            "fills": {o["label"]: round(o["fill"], 4) for o in opts},
        })
    return results
