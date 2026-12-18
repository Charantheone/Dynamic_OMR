from fastapi.testclient import TestClient
from app.main import app
from PIL import Image, ImageDraw
import uuid, base64, io


def auth_headers(client: TestClient):
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    return {"X-Session-Token": token}


def make_test_image():
    img = Image.new("RGB", (1200, 1600), "white")
    d = ImageDraw.Draw(img)
    # corner marks
    for x,y in [(60,60),(1100,60),(60,1500),(1100,1500)]:
        d.rectangle([x,y,x+40,y+40], fill="black")
    d.rectangle([80,80,1120,1520], outline="black", width=3)
    buf = io.BytesIO(); img.save(buf, format="PNG"); return buf.getvalue()


def test_scan_upload_and_process():
    with TestClient(app) as client:
        h = auth_headers(client)
        exam = client.post("/api/exams", headers=h, json={"name":"Scan Exam","code":f"SC-{uuid.uuid4().hex[:6].upper()}","total_marks":100,"total_questions":20}).json()
        content = make_test_image()
        up = client.post("/api/scans/batches/upload-base64", headers=h, json={"exam_id": exam["id"], "filename": "scan.png", "content_base64": base64.b64encode(content).decode("ascii")})
        assert up.status_code == 200
        batch_id = up.json()["id"]
        proc = client.post(f"/api/scans/batches/{batch_id}/process", headers=h)
        assert proc.status_code == 200
        body = proc.json()
        assert body["total"] == 1
        pages = client.get(f"/api/scans/batches/{batch_id}/pages", headers=h).json()
        assert len(pages) == 1
        assert pages[0]["status"] in {"processed", "needs_review"}
