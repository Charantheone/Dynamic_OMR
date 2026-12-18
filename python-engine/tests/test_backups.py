from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from pathlib import Path
import base64, uuid


def auth_headers(client):
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 200
    return {"X-Session-Token": r.json()["access_token"]}


def test_backup_create_validate_restore():
    with TestClient(app) as client:
        h = auth_headers(client)
        code = f"BK-{uuid.uuid4().hex[:6].upper()}"
        exam = client.post("/api/exams", headers=h, json={"name":"Backup Exam","code":code,"total_marks":10,"total_questions":10}).json()
        created = client.post("/api/backups/create", headers=h, json={"include_exams": True, "include_config": True, "note": "test"})
        assert created.status_code == 200
        body = created.json()
        backup_path = Path(body["backup_path"])
        assert backup_path.exists()
        listed = client.get("/api/backups", headers=h)
        assert listed.status_code == 200
        assert any(item["path"] == body["backup_path"] for item in listed.json())
        validated = client.post("/api/backups/validate", headers=h, json={"path": body["backup_path"]})
        assert validated.status_code == 200
        # mutate data then restore
        deleted = client.delete(f"/api/exams/{exam['id']}", headers=h)
        assert deleted.status_code == 200
        restored = client.post("/api/backups/restore", headers=h, json={"path": body["backup_path"]})
        assert restored.status_code == 200
        exams = client.get("/api/exams", headers=h).json()
        assert any(e["code"] == code for e in exams)
        # download base64
        download = client.get(f"/api/backups/file-base64?path={body['backup_path']}", headers=h)
        assert download.status_code == 200
        assert base64.b64decode(download.json()["content_base64"])[:2] == b"PK"
