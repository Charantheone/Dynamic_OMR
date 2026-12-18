from __future__ import annotations

import json
import shutil
import sqlite3
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import settings


MANIFEST_NAME = "backup_manifest.json"


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def _copy_sqlite_db(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    src_conn = sqlite3.connect(str(src))
    try:
        dst_conn = sqlite3.connect(str(dst))
        try:
            src_conn.backup(dst_conn)
        finally:
            dst_conn.close()
    finally:
        src_conn.close()


def create_backup(*, include_exams: bool = True, include_config: bool = True, note: str = "") -> dict:
    data_dir = settings.resolved_data_dir
    backups_dir = data_dir / "Backups"
    backups_dir.mkdir(parents=True, exist_ok=True)
    temp_root = data_dir / "Temp" / f"backup_{uuid.uuid4().hex}"
    staging = temp_root / "staging"
    staging.mkdir(parents=True, exist_ok=True)
    db_src = settings.database_path
    if not db_src.exists():
        raise ValueError("Database file not found")
    db_dst = staging / "database" / "omr.db"
    _copy_sqlite_db(db_src, db_dst)

    copied = {"database": True, "exams": False, "config": False}
    if include_exams and (data_dir / "Exams").exists():
        shutil.copytree(data_dir / "Exams", staging / "Exams")
        copied["exams"] = True
    if include_config and (data_dir / "Config").exists():
        shutil.copytree(data_dir / "Config", staging / "Config")
        copied["config"] = True

    manifest = {
        "format": "omr-backup-v1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "app_version": settings.app_version,
        "note": note,
        "includes": copied,
        "database_path": "database/omr.db",
    }
    (staging / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    backup_name = f"omr_backup_{_timestamp()}_{uuid.uuid4().hex[:8]}.zip"
    backup_path = backups_dir / backup_name
    with zipfile.ZipFile(backup_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in staging.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(staging).as_posix())

    shutil.rmtree(temp_root, ignore_errors=True)
    return {
        "backup_path": str(backup_path),
        "backup_name": backup_name,
        "manifest": manifest,
        "size_bytes": backup_path.stat().st_size,
    }


def list_backups() -> list[dict]:
    backups_dir = settings.resolved_data_dir / "Backups"
    backups_dir.mkdir(parents=True, exist_ok=True)
    items = []
    for path in sorted(backups_dir.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True):
        entry = {"name": path.name, "path": str(path), "size_bytes": path.stat().st_size, "modified_at": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()}
        try:
            with zipfile.ZipFile(path, "r") as zf:
                if MANIFEST_NAME in zf.namelist():
                    entry["manifest"] = json.loads(zf.read(MANIFEST_NAME).decode("utf-8"))
        except Exception:
            entry["manifest"] = None
        items.append(entry)
    return items


def validate_backup(backup_path: Path) -> dict:
    if not backup_path.exists():
        raise ValueError("Backup file not found")
    if backup_path.suffix.lower() != ".zip":
        raise ValueError("Backup must be a .zip file")
    with zipfile.ZipFile(backup_path, "r") as zf:
        names = set(zf.namelist())
        if MANIFEST_NAME not in names:
            raise ValueError("Backup manifest is missing")
        manifest = json.loads(zf.read(MANIFEST_NAME).decode("utf-8"))
        if manifest.get("format") != "omr-backup-v1":
            raise ValueError("Unsupported backup format")
        db_path = manifest.get("database_path") or "database/omr.db"
        if db_path not in names:
            raise ValueError("Backup database file is missing")
        bad = [name for name in names if name.startswith("/") or name.startswith("\\") or ".." in Path(name).parts]
        if bad:
            raise ValueError("Backup archive contains unsafe paths")
    return manifest


def restore_backup(backup_path: Path) -> dict:
    manifest = validate_backup(backup_path)
    data_dir = settings.resolved_data_dir
    temp_root = data_dir / "Temp" / f"restore_{uuid.uuid4().hex}"
    extract_dir = temp_root / "extract"
    extract_dir.mkdir(parents=True, exist_ok=True)
    pre_restore = None
    try:
        with zipfile.ZipFile(backup_path, "r") as zf:
            zf.extractall(extract_dir)

        # Safety backup of current state before restore
        pre_restore = create_backup(include_exams=True, include_config=True, note="Auto backup before restore")

        db_src = extract_dir / manifest.get("database_path", "database/omr.db")
        if not db_src.exists():
            raise ValueError("Extracted database file missing")
        # Restore DB in place (safer on Windows when file exists)
        db_target = settings.database_path
        db_target.parent.mkdir(parents=True, exist_ok=True)
        _copy_sqlite_db(db_src, db_target)

        includes = manifest.get("includes") or {}
        if includes.get("exams") and (extract_dir / "Exams").exists():
            target = data_dir / "Exams"
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(extract_dir / "Exams", target)
        if includes.get("config") and (extract_dir / "Config").exists():
            target = data_dir / "Config"
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(extract_dir / "Config", target)

        return {"status": "ok", "restored_from": str(backup_path), "manifest": manifest, "pre_restore_backup": pre_restore}
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)
