from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.api.health import router as health_router
from app.api.auth import router as auth_router
from app.api.exams import router as exams_router
from app.api.students import router as students_router
from app.api.templates import router as templates_router
from app.api.generation import router as generation_router
from app.api.scans import router as scans_router
from app.api.evaluation import router as evaluation_router
from app.api.scan_review import router as scan_review_router
from app.api.backups import router as backups_router
from app.api.settings import router as settings_router
from app.api.dashboard import router as dashboard_router
from app.core.config import settings
from app.core.security import hash_password
from app.database.db import Base, engine, SessionLocal
import app.models  # noqa: F401
import uuid
from datetime import datetime, timezone


def _ensure_sqlite_schema():
    # Lightweight dev-safe schema patching for Phase 2 on top of Phase 1 DB.
    with engine.begin() as conn:
        cols = [r[1] for r in conn.execute(text("PRAGMA table_info(users)")).fetchall()]
        if cols and "full_name" not in cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN full_name VARCHAR(200) NOT NULL DEFAULT ''"))
        sheet_cols = [r[1] for r in conn.execute(text("PRAGMA table_info(generated_sheets)")).fetchall()]
        if sheet_cols:
            if "sheet_group_id" not in sheet_cols:
                conn.execute(text("ALTER TABLE generated_sheets ADD COLUMN sheet_group_id VARCHAR(36)"))
            if "sheet_slot" not in sheet_cols:
                conn.execute(text("ALTER TABLE generated_sheets ADD COLUMN sheet_slot INTEGER NOT NULL DEFAULT 1"))
            if "sheets_per_page" not in sheet_cols:
                conn.execute(text("ALTER TABLE generated_sheets ADD COLUMN sheets_per_page INTEGER NOT NULL DEFAULT 1"))
        page_cols = [r[1] for r in conn.execute(text("PRAGMA table_info(scan_pages)")).fetchall()]
        if page_cols:
            if "sheet_id" not in page_cols:
                conn.execute(text("ALTER TABLE scan_pages ADD COLUMN sheet_id VARCHAR(36)"))
            if "sheet_slot" not in page_cols:
                conn.execute(text("ALTER TABLE scan_pages ADD COLUMN sheet_slot INTEGER"))
            if "slot_count" not in page_cols:
                conn.execute(text("ALTER TABLE scan_pages ADD COLUMN slot_count INTEGER"))



def _bootstrap_admin():
    db = SessionLocal()
    try:
        from app.models.base_models import User
        admin = db.query(User).filter(User.role == "admin").first()
        if not admin:
            user = User(
                id=str(uuid.uuid4()),
                username="admin",
                full_name="Administrator",
                password_hash=hash_password("admin123"),
                role="admin",
                is_active=True,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )
            db.add(user)
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.resolved_data_dir  # ensure directories
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_schema()
    Base.metadata.create_all(bind=engine)
    _bootstrap_admin()
    yield


app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "null"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(exams_router)
app.include_router(students_router)
app.include_router(templates_router)
app.include_router(generation_router)
app.include_router(scans_router)
app.include_router(evaluation_router)
app.include_router(scan_review_router)
app.include_router(backups_router)
app.include_router(settings_router)
app.include_router(dashboard_router)
