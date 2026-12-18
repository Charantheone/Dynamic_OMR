from __future__ import annotations
import json, uuid, base64
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy.orm import Session
from app.models.base_models import InstitutionSetting
from app.core.config import settings as app_settings
from app.schemas.settings import InstitutionProfile, BrandingSettings, PrintSettings, AppPreferences

DEFAULT_PRINT = PrintSettings().model_dump()
DEFAULT_PREFS = AppPreferences().model_dump()


def _now():
    return datetime.now(timezone.utc)


def get_or_create_settings(db: Session) -> InstitutionSetting:
    row = db.query(InstitutionSetting).order_by(InstitutionSetting.created_at.asc()).first()
    if row:
        return row
    row = InstitutionSetting(id=str(uuid.uuid4()), created_at=_now(), updated_at=_now(),
                             print_settings_json=json.dumps(DEFAULT_PRINT), preferences_json=json.dumps(DEFAULT_PREFS))
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def settings_to_dict(row: InstitutionSetting) -> dict:
    try:
        print_s = {**DEFAULT_PRINT, **(json.loads(row.print_settings_json or "{}"))}
    except Exception:
        print_s = DEFAULT_PRINT.copy()
    try:
        prefs = {**DEFAULT_PREFS, **(json.loads(row.preferences_json or "{}"))}
    except Exception:
        prefs = DEFAULT_PREFS.copy()
    profile = {k: getattr(row, k) for k in InstitutionProfile.model_fields.keys()}
    branding = {k: getattr(row, k) for k in BrandingSettings.model_fields.keys()}
    logo_url = f"/api/settings/institution/logo?ts={int(row.updated_at.timestamp())}" if row.logo_path else None
    return {
        "profile": profile,
        "branding": branding,
        "print": print_s,
        "preferences": prefs,
        "logo": {
            "has_logo": bool(row.logo_path),
            "url": logo_url,
            "original_name": row.logo_original_name,
            "mime_type": row.logo_mime_type,
            "size": row.logo_size,
            "path_exists": bool(row.logo_path and Path(row.logo_path).exists()),
        },
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


def apply_profile(row: InstitutionSetting, data: InstitutionProfile, user_id: str | None):
    for k, v in data.model_dump().items():
        setattr(row, k, v)
    row.updated_by = user_id
    row.updated_at = _now()


def apply_branding(row: InstitutionSetting, data: BrandingSettings, user_id: str | None):
    for k, v in data.model_dump().items():
        setattr(row, k, v)
    row.updated_by = user_id
    row.updated_at = _now()


def apply_print(row: InstitutionSetting, data: PrintSettings, user_id: str | None):
    d = data.model_dump()
    if d["margin_top_mm"] + d["header_height_mm"] > 80:
        raise ValueError("Header area is too large and may overlap sheet content/QR area.")
    if d["margin_bottom_mm"] + d["footer_height_mm"] > 60:
        raise ValueError("Footer area is too large and may overlap registration marks.")
    row.print_settings_json = json.dumps(d)
    row.updated_by = user_id
    row.updated_at = _now()


def apply_preferences(row: InstitutionSetting, data: AppPreferences, user_id: str | None):
    row.preferences_json = json.dumps(data.model_dump())
    row.updated_by = user_id
    row.updated_at = _now()


ALLOWED_LOGO_TYPES = {"image/png": "png", "image/jpeg": "jpg", "image/jpg": "jpg", "image/svg+xml": "svg"}


def _sniff_mime(content: bytes) -> str | None:
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    head = content.lstrip()[:2000].lower()
    if head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in head) or (head.startswith(b"<") and b"<svg" in head):
        return "image/svg+xml"
    return None


def _detect_image(content: bytes, mime_type: str, filename: str) -> tuple[str, tuple[int,int] | None]:
    sniffed = _sniff_mime(content)
    mt = (sniffed or (mime_type or "").lower().strip())
    ext = ALLOWED_LOGO_TYPES.get(mt)
    if not ext:
        raise ValueError("Unsupported logo format. Use PNG, JPG, or safe SVG.")
    if ext == "svg":
        lower = content.lower()
        forbidden = [b"<script", b"javascript:", b"onload=", b"onerror=", b"foreignobject", b"<iframe", b"<embed"]
        if any(f in lower for f in forbidden):
            raise ValueError("SVG contains unsafe content.")
    dims = None
    if ext in ("png","jpg"):
        try:
            from PIL import Image
            import io
            img = Image.open(io.BytesIO(content))
            dims = img.size
            img.close()
        except Exception:
            dims = None
    return mt, dims


def save_logo(row: InstitutionSetting, *, filename: str, content_base64: str, mime_type: str, user_id: str | None) -> dict:
    try:
        content = base64.b64decode(content_base64, validate=True)
    except Exception:
        raise ValueError("Invalid logo file content")
    if len(content) > 2 * 1024 * 1024:
        raise ValueError("Logo file is too large (max 2 MB).")
    detected_mime, dims = _detect_image(content, mime_type, filename)
    ext = ALLOWED_LOGO_TYPES[detected_mime]
    branding_dir = app_settings.resolved_data_dir / "Config" / "Branding"
    branding_dir.mkdir(parents=True, exist_ok=True)
    new_path = branding_dir / f"logo_{uuid.uuid4().hex}.{ext}"
    new_path.write_bytes(content)
    old_path = Path(row.logo_path) if row.logo_path else None
    row.logo_path = str(new_path)
    row.logo_original_name = Path(filename).name[:255] or f"logo.{ext}"
    row.logo_mime_type = detected_mime
    row.logo_size = len(content)
    row.updated_by = user_id
    row.updated_at = _now()
    return {"path": str(new_path), "old_path": str(old_path) if old_path else None, "dimensions": dims, "mime_type": detected_mime, "size": len(content)}


def delete_logo_file(path: str | None):
    if not path:
        return
    p = Path(path)
    try:
        branding_dir = (app_settings.resolved_data_dir / "Config" / "Branding").resolve()
        rp = p.resolve()
        if branding_dir in rp.parents and rp.exists():
            rp.unlink()
    except Exception:
        pass
