from fastapi.testclient import TestClient
from app.main import app
import uuid


def auth_headers(client: TestClient):
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    return {"X-Session-Token": token}


def test_health_ok():
    with TestClient(app) as client:
        r = client.get("/api/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["database"] == "ok"


def test_auth_and_exam_crud():
    with TestClient(app) as client:
        headers = auth_headers(client)
        me = client.get("/api/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["role"] == "admin"

        code = f"MT-{uuid.uuid4().hex[:6].upper()}"
        create = client.post("/api/exams", headers=headers, json={
            "name": "Mid Term", "code": code, "academic_year": "2026", "total_marks": 100, "total_questions": 50
        })
        assert create.status_code == 201
        exam = create.json()
        assert exam["code"] == code

        lst = client.get("/api/exams", headers=headers)
        assert lst.status_code == 200
        assert any(e["id"] == exam["id"] for e in lst.json())


def test_student_create_list():
    with TestClient(app) as client:
        headers = auth_headers(client)
        reg = f"REG-{uuid.uuid4().hex[:6].upper()}"
        hall = f"HALL-{uuid.uuid4().hex[:6].upper()}"
        r = client.post("/api/students", headers=headers, json={
            "registration_number": reg, "hall_ticket_number": hall, "name": "Test Student", "class_name": "10"
        })
        assert r.status_code == 201
        lst = client.get(f"/api/students?q={reg}", headers=headers)
        assert lst.status_code == 200
        assert any(s["registration_number"] == reg for s in lst.json())
