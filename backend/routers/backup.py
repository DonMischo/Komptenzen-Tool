# routers/backup.py — server-side dumps, listing, download and restore
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse

import backup_service
from db_schema import list_report_dbs
from deps import get_current_admin, get_current_user
from schemas import BackupRunResponse, DumpItem, DumpListResponse, RestoreRequest

router = APIRouter()


def _require_db(request: Request, db: str | None) -> str:
    """Resolve the target DB from an explicit param or the X-Active-DB header."""
    name = db or request.headers.get("x-active-db")
    if not name:
        raise HTTPException(400, "Keine Datenbank ausgewählt")
    if name not in list_report_dbs():
        raise HTTPException(404, "Datenbank nicht gefunden")
    return name


@router.post("/run", response_model=BackupRunResponse)
def run_backup(request: Request, _: str = Depends(get_current_user)):
    """Manual dump of the active DB into the server dump folder (always writes)."""
    db_name = _require_db(request, None)
    try:
        path = backup_service.create_backup(db_name, force=True)
    except Exception as e:
        raise HTTPException(500, f"Dump fehlgeschlagen: {e}")
    return BackupRunResponse(db=db_name, created=path.name if path else None)


@router.get("/list", response_model=DumpListResponse)
def list_backups(request: Request, db: str | None = None, _: str = Depends(get_current_user)):
    db_name = _require_db(request, db)
    dumps = [DumpItem(**d) for d in backup_service.list_dumps(db_name)]
    return DumpListResponse(db=db_name, dumps=dumps)


@router.get("/download")
def download_backup(filename: str, request: Request, db: str | None = None,
                    _: str = Depends(get_current_user)):
    db_name = _require_db(request, db)
    try:
        path = backup_service._safe_dump_path(db_name, filename)
    except (ValueError, FileNotFoundError):
        raise HTTPException(404, "Dump nicht gefunden")
    return FileResponse(path, media_type="application/sql", filename=filename)


@router.post("/restore")
def restore_backup(req: RestoreRequest, _: str = Depends(get_current_admin)):
    """Restore a stored dump into its DB. Destructive — admin only."""
    if req.db not in list_report_dbs():
        raise HTTPException(404, "Datenbank nicht gefunden")
    try:
        backup_service.restore(req.db, req.filename)
    except (ValueError, FileNotFoundError):
        raise HTTPException(404, "Dump nicht gefunden")
    except Exception as e:
        raise HTTPException(500, f"Wiederherstellung fehlgeschlagen: {e}")
    return {"ok": True, "db": req.db}
