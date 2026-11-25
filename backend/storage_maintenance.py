"""Explicit SQLite backup, recovery, and integrity helpers for local operations."""

from pathlib import Path
import os
import sqlite3
import uuid
from contextlib import closing


def sqlite_integrity_check(database_path: str | Path) -> str:
    path = Path(database_path)
    if not path.is_file():
        raise FileNotFoundError(f"SQLite database does not exist: {path}")
    with closing(sqlite3.connect(path)) as connection:
        result = connection.execute("PRAGMA integrity_check").fetchone()
    if not result or result[0] != "ok":
        raise RuntimeError(f"SQLite integrity check failed for {path}")
    return result[0]


def sqlite_storage_report(database_path: str | Path) -> dict:
    """Return local monitoring facts without exposing records or credentials."""
    path = Path(database_path)
    if not path.is_file():
        return {"exists": False, "size_bytes": None, "integrity": "UNAVAILABLE"}
    return {"exists": True, "size_bytes": path.stat().st_size, "integrity": sqlite_integrity_check(path)}


def configured_gps_retention_days() -> int | None:
    """No deletion is enabled by default; deployments must set an approved positive value."""
    value = os.getenv("RATHNITI_GPS_RETENTION_DAYS")
    if value is None or not value.strip():
        return None
    try:
        days = int(value)
    except ValueError as exc:
        raise ValueError("RATHNITI_GPS_RETENTION_DAYS must be a positive whole number.") from exc
    if days <= 0:
        raise ValueError("RATHNITI_GPS_RETENTION_DAYS must be a positive whole number.")
    return days


def backup_sqlite_database(source_path: str | Path, backup_path: str | Path) -> Path:
    """Create a consistent SQLite backup without replacing an existing backup."""
    source, destination = Path(source_path), Path(backup_path)
    if not source.is_file():
        raise FileNotFoundError(f"SQLite source does not exist: {source}")
    if destination.exists():
        raise FileExistsError(f"Backup already exists and will not be overwritten: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f"{destination.name}.{uuid.uuid4().hex}.tmp")
    try:
        src = sqlite3.connect(source)
        dst = sqlite3.connect(temporary)
        try:
            src.backup(dst)
        finally:
            src.close()
            dst.close()
        sqlite_integrity_check(temporary)
        temporary.replace(destination)
        return destination
    finally:
        if temporary.exists():
            temporary.unlink()


def restore_sqlite_backup(backup_path: str | Path, restore_path: str | Path) -> Path:
    """Restore to a new path only; callers must never target the active DB in place."""
    backup, destination = Path(backup_path), Path(restore_path)
    if destination.exists():
        raise FileExistsError(f"Restore target already exists and will not be overwritten: {destination}")
    sqlite_integrity_check(backup)
    return backup_sqlite_database(backup, destination)
