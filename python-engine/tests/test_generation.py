from fastapi.testclient import TestClient
from app.main import app
import uuid, base64


def auth_headers(client: TestClient):
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    return {"X-Session-Token": token}


def test_generate_sheet_pdf_and_record():
    with TestClient(app) as client:
        h = auth_headers(client)
        exam = client.post("/api/exams", headers=h, json={"name":"Gen Exam","code":f"GEN-{uuid.uuid4().hex[:6].upper()}","total_marks":100,"total_questions":20}).json()
        student = client.post("/api/students", headers=h, json={"registration_number":f"R{uuid.uuid4().hex[:6]}","hall_ticket_number":f"H{uuid.uuid4().hex[:6]}","name":"Sheet Student"}).json()
        reg = client.post(f"/api/students/{exam['id']}/register/{student['id']}", headers=h)
        assert reg.status_code == 200
        tpl = client.post("/api/templates", headers=h, json={"exam_id":exam["id"],"name":"Tpl","version":{"total_questions":20,"options_per_question":4,"columns_count":2,"bubble_radius_mm":3.0}}).json()
        ver = client.get(f"/api/templates/{tpl['id']}/versions", headers=h).json()[0]
        pub = client.post(f"/api/templates/versions/{ver['id']}/publish", headers=h)
        assert pub.status_code == 200

        gen = client.post("/api/generate/sheets", headers=h, json={"exam_id": exam["id"], "template_version_id": ver["id"]})
        assert gen.status_code == 200
        body = gen.json()
        assert body["count"] == 1
        sheet = body["sheets"][0]
        assert sheet["sheet_code"]

        got = client.get(f"/api/generate/sheets/{sheet['sheet_id']}/file-base64", headers=h)
        assert got.status_code == 200
        data = got.json()
        pdf = base64.b64decode(data["content_base64"])
        assert pdf[:4] == b"%PDF"
        assert len(pdf) > 1000
