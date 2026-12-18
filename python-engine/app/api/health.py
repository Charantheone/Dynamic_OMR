from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.core.config import settings
from app.core.security import require_app_token
from app.database.db import get_db

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health(db: Session = Depends(get_db), _: None = Depends(require_app_token)):
    db_status = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
    overall = "ok" if db_status == "ok" else "error"
    return {
        "status": overall,
        "service": "omr-backend",
        "version": settings.app_version,
        "database": db_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dataDir": str(settings.resolved_data_dir),
    }
