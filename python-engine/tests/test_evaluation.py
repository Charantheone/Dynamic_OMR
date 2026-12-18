from fastapi.testclient import TestClient
from app.main import app
from PIL import Image, ImageDraw
from pathlib import Path
import uuid, base64, io


def auth_headers(client):
    r = client.post("/api/auth/login", json={"username":"admin","password":"admin123"})
    assert r.status_code == 200
    return {"X-Session-Token": r.json()["access_token"]}


def test_bubble_detection_unit():
    from app.omr.processor import detect_bubbles, _mm_to_px
    from app.services.template_geometry import compute_layout
    import numpy as np, cv2
    img = np.full((2339,1654,3), 255, dtype=np.uint8)
    layout = {"total_questions":20,"options_per_question":4,"columns_count":1,"bubble_radius_mm":3.0}
    geom = compute_layout({**layout, "layout_json": {"layout_mode": "standard"}})
    q1a = next(p for p in geom["positions"] if p["question"] == 1 and p["option_label"] == "A")
    cx, cy = _mm_to_px(float(q1a["x_mm"]), float(q1a["y_mm"]))
    cv2.circle(img, (cx, cy), 24, (0,0,0), -1)
    res = detect_bubbles(img, layout)
    assert len(res) == 20
    assert res[0]["selected_option"] == "A"
    assert res[1]["is_blank"]


def test_reference_detection_ignores_option_letters_inside_bubbles():
    from app.omr.processor import detect_bubbles, _mm_to_px
    from app.services.template_geometry import compute_layout
    import numpy as np, cv2
    geom = compute_layout({"total_questions": 20, "options_per_question": 4, "columns_count": 4, "bubble_radius_mm": 2.5, "layout_mode": "reference"})
    img = np.full((2339, 1654, 3), 255, dtype=np.uint8)
    q1 = [p for p in geom["positions"] if int(p["question"]) == 1]
    for p in q1:
        cx, cy = _mm_to_px(float(p["x_mm"]), float(p["y_mm"]))
        cv2.putText(img, p["option_label"], (cx - 5, cy + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 1, cv2.LINE_AA)
    filled = next(p for p in q1 if p["option_label"] == "B")
    cx, cy = _mm_to_px(float(filled["x_mm"]), float(filled["y_mm"]))
    r_px = max(6, int(round((float(filled["r_mm"]) / 210.0) * img.shape[1] * 0.82)))
    cv2.circle(img, (cx, cy), r_px, (0, 0, 0), -1)
    results = detect_bubbles(img, {"layout_json": geom})
    assert len(results) == 20
    assert results[0]["selected_option"] == "B"
    assert all(r["is_blank"] for r in results[1:])


def test_scoring_flow():
    with TestClient(app) as client:
        h = auth_headers(client)
        exam = client.post("/api/exams", headers=h, json={"name":"Eval Exam","code":f"EV-{uuid.uuid4().hex[:6].upper()}","total_marks":100,"total_questions":20}).json()
        ak = client.post("/api/evaluation/answer-keys", headers=h, json={"exam_id":exam["id"],"name":"Key","items":[{"question_number":i,"correct_option":"A" if i%2 else "B","marks":1} for i in range(1,21)]})
        assert ak.status_code == 200
        key_id = ak.json()["id"]
        # Create a template so scan processing has bubble geometry
        tpl = client.post("/api/templates", headers=h, json={"exam_id":exam["id"],"name":"TT","description":"","version":{"total_questions":20,"options_per_question":4,"columns_count":1,"bubble_radius_mm":3.0,"page_size":"A4","orientation":"portrait","layout_json":{}}}).json()
        versions = client.get(f"/api/templates/{tpl['id']}/versions", headers=h).json()
        # upload & process a blank scan
        img = Image.new("RGB", (1200, 1600), "white")
        d = ImageDraw.Draw(img)
        for x,y in [(60,60),(1100,60),(60,1500),(1100,1500)]: d.rectangle([x,y,x+40,y+40], fill="black")
        buf=io.BytesIO(); img.save(buf, format="PNG")
        up = client.post("/api/scans/batches/upload-base64", headers=h, json={"exam_id":exam["id"],"filename":"s.png","content_base64":base64.b64encode(buf.getvalue()).decode()})
        batch_id = up.json()["id"]
        proc = client.post(f"/api/scans/batches/{batch_id}/process", headers=h)
        assert proc.status_code == 200
        pages = client.get(f"/api/scans/batches/{batch_id}/pages", headers=h).json()
        score = client.post("/api/evaluation/score-page", headers=h, json={"scan_page_id":pages[0]["id"],"answer_key_id":key_id})
        assert score.status_code == 200
        assert score.json()["total_questions"] == 20
        responses = client.get(f"/api/scans/pages/{pages[0]['id']}/responses-full", headers=h).json()
        assert responses
        xlsx = client.get(f"/api/evaluation/results/export-base64?exam_id={exam['id']}", headers=h)
        assert xlsx.status_code == 200 and xlsx.json()["content_base64"]
        pdf = client.get(f"/api/evaluation/results/report-base64?exam_id={exam['id']}", headers=h)
        assert pdf.status_code == 200 and pdf.json()["content_base64"]
        analytics = client.get(f"/api/evaluation/analytics?exam_id={exam['id']}", headers=h)
        assert analytics.status_code == 200
        assert analytics.json()["evaluated_pages"] == 1
        assert len(analytics.json()["questions"]) == 20
        calibration = client.get(f"/api/evaluation/calibration?exam_id={exam['id']}", headers=h)
        assert calibration.status_code == 200
        assert calibration.json()["pages_scanned"] == 1
        preview = client.get(f"/api/scans/pages/{pages[0]['id']}/image?variant=processed", headers=h)
        assert preview.status_code == 200 and preview.json()["content_base64"]
        generated = client.post("/api/generate/calibration", headers=h, json={"exam_id":exam["id"],"template_version_id":versions[0]["id"]})
        assert generated.status_code == 200
        generated_body = generated.json()
        cal_bytes = Path(generated_body["pdf_path"]).read_bytes()
        cal_up = client.post("/api/scans/batches/upload-base64", headers=h, json={"exam_id":exam["id"],"filename":"cal.pdf","content_base64":base64.b64encode(cal_bytes).decode()})
        assert cal_up.status_code == 200
        cal_batch_id = cal_up.json()["id"]
        client.post(f"/api/scans/batches/{cal_batch_id}/process", headers=h)
        cal_pages = client.get(f"/api/scans/batches/{cal_batch_id}/pages", headers=h).json()
        analyzed = client.post("/api/evaluation/calibration/analyze", headers=h, json={"scan_page_id":cal_pages[0]["id"],"exam_id":exam["id"],"calibration_code":generated_body["sheet_code"],"expected_option":"A"})
        assert analyzed.status_code == 200
        assert analyzed.json()["samples"] == 20
        assert 0.1 <= analyzed.json()["thresholds"]["filled_thr"] <= 0.9
        current_thresholds = client.get("/api/evaluation/calibration/thresholds", headers=h)
        assert current_thresholds.json()["thresholds"]["filled_thr"] == analyzed.json()["thresholds"]["filled_thr"]
        patched = client.patch(f"/api/scans/responses/{responses[0]['id']}", headers=h, json={"selected_option":"A","is_blank":False})
        assert patched.status_code == 200
        assert patched.json()["selected_option"] == "A"
        assert patched.json()["rescore"]["score"] == 1
        rescored = client.get(f"/api/evaluation/results?exam_id={exam['id']}", headers=h).json()
        assert rescored[0]["score"] == 1
