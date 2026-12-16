# backup_service.py
# ---------------------------------------------------------------------------
"""
Server-side dump / restore / retention for report databases.

Dumps live under DUMP_DIR, one folder per report period (derived from the DB
name, e.g. reports_2025_26_hj → "2026_hj"). Files are timestamped plain-SQL
pg_dump output: "<folder>_YYYYmmddTHHMMSS.sql".

Retention (per folder), applied after every new dump:
  - keep everything <= 30 days old
  - keep the first dump of each calendar month
  - keep the 7 most recent dumps ALWAYS (even if older than 30 days)
  - otherwise delete dumps older than 12 years
The last-7 rule wins over the 12-year cut-off.
"""
from __future__ import annotations

import hashlib
import logging
import os
import re
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import create_engine, text

from db_schema import _pg_base_url, forget_engine, list_report_dbs

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DUMP_DIR = Path(os.environ.get("DUMP_DIR", "dumps"))

TS_FMT = "%Y%m%dT%H%M%S"
_TS_RE = re.compile(r"(\d{8}T\d{6})")

RETENTION_KEEP_DAYS = 30
RETENTION_KEEP_LAST = 7
RETENTION_MAX_YEARS = 12

_DB_RE = re.compile(r"^reports_(\d{4})_(\d{2})_(hj|ej)$")


# ---------------------------------------------------------------------------
# Naming
# ---------------------------------------------------------------------------

def folder_for(db_name: str) -> str:
    """Folder name for a report DB: reports_2025_26_hj → '2026_hj'.
    Falls back to a sanitised DB name for anything unexpected."""
    m = _DB_RE.match(db_name)
    if m:
        report_year = int(m.group(1)) + 1  # second year of the school year
        return f"{report_year}_{m.group(3)}"
    return re.sub(r"[^A-Za-z0-9_]", "_", db_name)


def _folder_path(db_name: str) -> Path:
    return DUMP_DIR / folder_for(db_name)


def _parse_ts(name: str) -> datetime | None:
    m = _TS_RE.search(name)
    if not m:
        return None
    try:
        return datetime.strptime(m.group(1), TS_FMT)
    except ValueError:
        return None


def _dump_paths(db_name: str) -> list[tuple[Path, datetime]]:
    """All dumps for a DB as (path, timestamp), oldest first."""
    folder = _folder_path(db_name)
    if not folder.is_dir():
        return []
    out: list[tuple[Path, datetime]] = []
    for p in folder.glob("*.sql"):
        ts = _parse_ts(p.name) or datetime.fromtimestamp(p.stat().st_mtime)
        out.append((p, ts))
    out.sort(key=lambda t: t[1])
    return out


def _safe_dump_path(db_name: str, filename: str) -> Path:
    """Resolve filename inside the DB's dump folder, rejecting traversal."""
    if "/" in filename or "\\" in filename or ".." in filename:
        raise ValueError("Ungültiger Dateiname")
    path = _folder_path(db_name) / filename
    if not path.is_file():
        raise FileNotFoundError(filename)
    return path


# ---------------------------------------------------------------------------
# pg connection helpers
# ---------------------------------------------------------------------------

def _conn_args_env() -> tuple[list[str], dict]:
    """Build (pg client args, env with PGPASSWORD) from POSTGRES_URL."""
    pg_url = _pg_base_url()
    env = os.environ.copy()
    args: list[str] = []
    m = re.match(r"postgresql://([^:]+):([^@]+)@([^:/]+)(?::(\d+))?", pg_url)
    if m:
        env["PGPASSWORD"] = m.group(2)
        args += ["-U", m.group(1), "-h", m.group(3)]
        if m.group(4):
            args += ["-p", m.group(4)]
    return args, env


def dump_bytes(db_name: str) -> bytes:
    """Return a plain-SQL pg_dump of db_name. Raises on failure."""
    args, env = _conn_args_env()
    cmd = ["pg_dump", "-Fp", *args, db_name]
    res = subprocess.run(cmd, capture_output=True, env=env, timeout=300)
    if res.returncode != 0:
        raise RuntimeError(f"pg_dump Fehler: {res.stderr.decode(errors='ignore')}")
    return res.stdout


# ---------------------------------------------------------------------------
# Retention
# ---------------------------------------------------------------------------

def retention_keep(dates: list[datetime], now: datetime | None = None) -> set[int]:
    """Given dump timestamps sorted ascending, return the indices to KEEP."""
    now = now or datetime.now()
    n = len(dates)
    keep: set[int] = set()

    # last 7 always
    keep.update(range(max(0, n - RETENTION_KEEP_LAST), n))

    cutoff_days = now - timedelta(days=RETENTION_KEEP_DAYS)
    cutoff_years = now - timedelta(days=int(365.25 * RETENTION_MAX_YEARS))

    # everything within the recent window
    for i, d in enumerate(dates):
        if d >= cutoff_days:
            keep.add(i)

    # first dump of each month (kept only within the 12-year window)
    first_of_month: dict[tuple[int, int], int] = {}
    for i, d in enumerate(dates):          # ascending → first seen is earliest
        first_of_month.setdefault((d.year, d.month), i)
    for i in first_of_month.values():
        if dates[i] >= cutoff_years:
            keep.add(i)

    return keep


def prune(db_name: str, now: datetime | None = None) -> list[str]:
    """Apply the retention policy; return the deleted filenames."""
    paths = _dump_paths(db_name)
    if not paths:
        return []
    keep = retention_keep([d for _, d in paths], now=now)
    deleted: list[str] = []
    for i, (p, _) in enumerate(paths):
        if i not in keep:
            p.unlink(missing_ok=True)
            deleted.append(p.name)
    return deleted


# ---------------------------------------------------------------------------
# Create / list / restore
# ---------------------------------------------------------------------------

def list_dumps(db_name: str) -> list[dict]:
    """Metadata for a DB's dumps, newest first."""
    out = [
        {"filename": p.name, "created": ts.isoformat(timespec="seconds"), "size": p.stat().st_size}
        for p, ts in _dump_paths(db_name)
    ]
    out.reverse()
    return out


def create_backup(db_name: str, *, force: bool = False, now: datetime | None = None) -> Path | None:
    """Dump db_name to its folder.

    Automatic mode (force=False): at most one dump per calendar day, and only
    if the content changed since the most recent dump. Returns the new path,
    or None when skipped. Manual mode (force=True) always writes.
    """
    now = now or datetime.now()
    data = dump_bytes(db_name)
    paths = _dump_paths(db_name)

    if not force:
        if any(ts.date() == now.date() for _, ts in paths):
            return None  # already backed up today
        if paths:
            prev = paths[-1][0].read_bytes()
            if hashlib.sha256(prev).digest() == hashlib.sha256(data).digest():
                return None  # unchanged since last dump

    folder = _folder_path(db_name)
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{folder_for(db_name)}_{now.strftime(TS_FMT)}.sql"
    out.write_bytes(data)
    prune(db_name, now=now)
    return out


def restore(db_name: str, filename: str) -> None:
    """Replace db_name with the contents of one of its stored dumps.

    The dump is loaded into a scratch database that takes db_name's place only
    once it loaded completely, so a broken file leaves the current data alone.
    """
    path = _safe_dump_path(db_name, filename)
    # Neither name starts with "reports_": never listed, dumped or auto-selected.
    new_db = f"restore_new_{db_name}"[:63]
    old_db = f"restore_old_{db_name}"[:63]

    admin_url = f"{_pg_base_url()}/postgres"
    admin = create_engine(admin_url, isolation_level="AUTOCOMMIT", future=True)
    try:
        with admin.connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{new_db}" WITH (FORCE)'))
            conn.execute(text(f'CREATE DATABASE "{new_db}"'))
            try:
                args, env = _conn_args_env()
                cmd = ["psql", "-v", "ON_ERROR_STOP=1", *args, "-d", new_db, "-f", str(path)]
                res = subprocess.run(cmd, capture_output=True, env=env, timeout=300)
                if res.returncode != 0:
                    raise RuntimeError(f"psql restore Fehler: {res.stderr.decode(errors='ignore')}")
                _swap_in(conn, db_name, new_db, old_db)
            finally:
                conn.execute(text(f'DROP DATABASE IF EXISTS "{new_db}" WITH (FORCE)'))
    finally:
        admin.dispose()
        forget_engine(db_name)  # force a fresh engine for the restored DB


def _swap_in(conn, db_name: str, new_db: str, old_db: str) -> None:
    """Rename new_db to db_name, keeping the previous one until that worked."""
    forget_engine(db_name)  # release our own pooled connections
    conn.execute(text(f'DROP DATABASE IF EXISTS "{old_db}" WITH (FORCE)'))
    exists = conn.execute(
        text("SELECT 1 FROM pg_database WHERE datname = :d"), {"d": db_name}
    ).first() is not None
    if not exists:
        conn.execute(text(f'ALTER DATABASE "{new_db}" RENAME TO "{db_name}"'))
        return
    current = db_name
    try:
        conn.execute(text(f'ALTER DATABASE "{db_name}" WITH ALLOW_CONNECTIONS false'))
        conn.execute(
            text(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname = :d AND pid <> pg_backend_pid()"
            ),
            {"d": db_name},
        )
        conn.execute(text(f'ALTER DATABASE "{db_name}" RENAME TO "{old_db}"'))
        current = old_db
        conn.execute(text(f'ALTER DATABASE "{new_db}" RENAME TO "{db_name}"'))
    except Exception:
        if current == old_db:
            conn.execute(text(f'ALTER DATABASE "{old_db}" RENAME TO "{db_name}"'))
        conn.execute(text(f'ALTER DATABASE "{db_name}" WITH ALLOW_CONNECTIONS true'))
        raise
    conn.execute(text(f'DROP DATABASE IF EXISTS "{old_db}" WITH (FORCE)'))


# ---------------------------------------------------------------------------
# Scheduler entry point
# ---------------------------------------------------------------------------

def run_all_backups(now: datetime | None = None) -> dict:
    """Automatic pass over every report DB. Never raises for one bad DB."""
    created: list[str] = []
    skipped: list[str] = []
    errors: dict[str, str] = {}
    for db_name in list_report_dbs():
        try:
            path = create_backup(db_name, now=now)
            (created if path else skipped).append(db_name)
        except Exception as exc:  # one DB failing must not stop the rest
            logger.warning("backup failed for %s: %s", db_name, exc)
            errors[db_name] = str(exc)
    return {"created": created, "skipped": skipped, "errors": errors}
