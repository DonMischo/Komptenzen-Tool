# routers/setup.py
from __future__ import annotations

import re
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import inspect as sa_inspect, text
from sqlalchemy.orm import Session

import backup_service
import db_schema
from student_loader import (
    count_students, sync_students_from_upload, preview_students_from_upload,
    ALL_UPDATE_FIELDS,
)
from db_schema import (
    SchoolYear, create_report_db, forget_engine, init_db, list_report_dbs,
    is_report_db_name, suggest_db_name, _pg_base_url, is_halbjahr,
)
from deps import get_current_admin, get_db
from schemas import (
    DatabaseCreateRequest, DatabaseListResponse, DatabaseSelectRequest,
    DatabaseSuggestResponse, ReportDayResponse, ReportDayUpdateRequest,
    SchemaStatusResponse, StudentImportResponse, StudentPreviewResponse,
)
from time_functions import fetch_halfyear_report_day, fetch_last_school_day

router = APIRouter()


# ---------------------------------------------------------------------------
# Public endpoint — no auth required
# ---------------------------------------------------------------------------

@router.get("/public/latest-db")
def public_latest_db():
    """Returns the latest report DB name so the client can auto-connect
    (stores it as the X-Active-DB header). No server-side engine switch."""
    dbs = [d for d in list_report_dbs() if is_report_db_name(d)]
    if not dbs:
        return {"db": None}
    return {"db": max(dbs, key=_term_order)}


def _term_order(name: str) -> tuple:
    """Newest term last: by school year, then half year before end of year.
    Names outside the usual pattern never count as newer than a regular one."""
    m = re.fullmatch(r"reports_(\d{4})_\d{2}_(hj|ej)", name)
    if not m:
        return (0, 0, 0, name)
    return (1, int(m.group(1)), 1 if m.group(2) == "ej" else 0, name)


# ---------------------------------------------------------------------------
# Databases
# ---------------------------------------------------------------------------

def _current_db(request: Request) -> str | None:
    return request.headers.get("x-active-db")


@router.get("/databases", response_model=DatabaseListResponse)
def list_databases(request: Request, _: str = Depends(get_current_admin)):
    dbs = list_report_dbs()
    return DatabaseListResponse(databases=dbs, current=_current_db(request))


@router.post("/databases", response_model=DatabaseListResponse)
def create_database(req: DatabaseCreateRequest, request: Request, _: str = Depends(get_current_admin)):
    if not re.match(r"^reports_\d{4}_\d{2}_(hj|ej)$", req.name):
        raise HTTPException(400, "Ungültiger Datenbankname (erwartet: reports_YYYY_YY_hj|ej)")
    existing = list_report_dbs()
    if req.name not in existing:
        create_report_db(req.name)
    init_db(drop=False, populate=True, db_name=req.name)
    return DatabaseListResponse(databases=list_report_dbs(), current=req.name)


@router.post("/databases/select")
def select_database(req: DatabaseSelectRequest, _: str = Depends(get_current_admin)):
    # Selection is client-side: the frontend stores the name and sends it as the
    # X-Active-DB header on every request. Here we only validate it exists.
    if req.name not in list_report_dbs():
        raise HTTPException(404, "Datenbank nicht gefunden")
    return {"ok": True, "db": req.name}


@router.delete("/databases/{name}")
def delete_database(name: str, confirm: str = "", _: str = Depends(get_current_admin)):
    # Defense-in-depth: the caller must echo the literal word DELETE. The UI
    # also requires the user to type it into a confirmation dialog.
    if confirm != "DELETE":
        raise HTTPException(400, "Löschen nicht bestätigt (confirm=DELETE erforderlich)")
    if not is_report_db_name(name) or name not in list_report_dbs():
        raise HTTPException(404, "Datenbank nicht gefunden")
    forget_engine(name)  # release our own pooled connections
    admin_url = f"{_pg_base_url()}/postgres"
    from sqlalchemy import create_engine
    eng = create_engine(admin_url, isolation_level="AUTOCOMMIT", future=True)
    try:
        with eng.connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
    finally:
        eng.dispose()
    forget_engine(name)
    return {"ok": True}


@router.get("/databases/suggest", response_model=DatabaseSuggestResponse)
def suggest_database(term: str = "hj", _: str = Depends(get_current_admin)):
    return DatabaseSuggestResponse(suggested=suggest_db_name(term))


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

def _schema_ready(db: Session) -> bool:
    try:
        inspector = sa_inspect(db.get_bind())
        return "subjects" in inspector.get_table_names()
    except Exception:
        return False


@router.get("/setup/schema-status", response_model=SchemaStatusResponse)
def schema_status(db: Session = Depends(get_db), _: str = Depends(get_current_admin)):
    ready = _schema_ready(db)
    count = 0
    if ready:
        try:
            count = count_students(db)
        except Exception:
            pass
    db_name = db.get_bind().url.database or ""
    return SchemaStatusResponse(db_name=db_name, schema_ready=ready, student_count=count)


@router.post("/setup/init-schema", response_model=SchemaStatusResponse)
def init_schema(db: Session = Depends(get_db), _: str = Depends(get_current_admin)):
    init_db(drop=False, populate=True, engine=db.get_bind())
    db_name = db.get_bind().url.database or ""
    return SchemaStatusResponse(db_name=db_name, schema_ready=True, student_count=count_students(db))


# ---------------------------------------------------------------------------
# Report day
# ---------------------------------------------------------------------------

def _get_school_year(db: Session) -> SchoolYear | None:
    return db.query(SchoolYear).order_by(SchoolYear.id.desc()).first()


@router.get("/setup/report-day", response_model=ReportDayResponse)
def get_report_day(db: Session = Depends(get_db), _: str = Depends(get_current_admin)):
    sy = _get_school_year(db)
    if sy is None:
        raise HTTPException(404, "Kein Schuljahreintrag vorhanden")
    rd = sy.report_day.strftime("%d.%m.%Y") if sy.report_day else None
    return ReportDayResponse(report_day=rd, school_year=sy.name, is_endjahr=sy.endjahr)


@router.put("/setup/report-day", response_model=ReportDayResponse)
def set_report_day(req: ReportDayUpdateRequest, db: Session = Depends(get_db), _: str = Depends(get_current_admin)):
    sy = _get_school_year(db)
    if sy is None:
        raise HTTPException(404, "Kein Schuljahreintrag vorhanden")
    try:
        sy.report_day = datetime.strptime(req.report_day, "%d.%m.%Y").date()
    except ValueError:
        raise HTTPException(400, "Ungültiges Datum (erwartet: DD.MM.YYYY)")
    db.commit()
    return ReportDayResponse(
        report_day=sy.report_day.strftime("%d.%m.%Y"),
        school_year=sy.name,
        is_endjahr=sy.endjahr,
    )


@router.get("/setup/report-day/fetch")
def fetch_report_day(type: str = "hj", _: str = Depends(get_current_admin)):
    try:
        if type == "ej":
            suggested = fetch_last_school_day()
        else:
            suggested = fetch_halfyear_report_day()
        return {"suggested": suggested}
    except Exception as e:
        raise HTTPException(502, f"Ferien-Daten konnten nicht geladen werden: {e}")


# ---------------------------------------------------------------------------
# Test data (development / demo)
# ---------------------------------------------------------------------------

@router.post("/setup/testdata")
def generate_testdata(_: str = Depends(get_current_admin), db: Session = Depends(get_db)):
    if is_halbjahr(db):
        from halbjahr_test_data import generate_halbjahr
        return {"message": generate_halbjahr(db)}
    from generate_test_data import generate_class_7ef
    msg = generate_class_7ef(ses=db)
    return {"message": msg}


@router.delete("/setup/testdata")
def remove_testdata(_: str = Depends(get_current_admin), db: Session = Depends(get_db)):
    from generate_test_data import clear_class_7ef
    if is_halbjahr(db):  # 7ef may still be there from before the half-year set
        from halbjahr_test_data import clear_halbjahr
        return {"message": f"{clear_halbjahr(db)} {clear_class_7ef(ses=db)}"}
    msg = clear_class_7ef(ses=db)
    return {"message": msg}


# ---------------------------------------------------------------------------
# Student import
# ---------------------------------------------------------------------------

@router.post("/setup/students/preview", response_model=StudentPreviewResponse)
async def preview_students(
    file: UploadFile = File(...),
    remove_missing: bool = Form(False),
    update_fields: str = Form("klasse,fehltage,zeugnistext,bemerkungen"),
    _: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    csv_bytes = await file.read()
    fields = {f.strip() for f in update_fields.split(",") if f.strip()}
    try:
        diff = preview_students_from_upload(csv_bytes, remove_missing, fields, ses=db)
    except Exception as e:
        raise HTTPException(400, str(e))
    return StudentPreviewResponse(**diff)


@router.post("/setup/students/upload", response_model=StudentImportResponse)
async def upload_students(
    file: UploadFile = File(...),
    remove_missing: bool = Form(False),
    update_fields: str = Form("klasse,fehltage"),
    _: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    csv_bytes = await file.read()
    fields = {f.strip() for f in update_fields.split(",") if f.strip()}
    try:
        added, updated, removed, errors = sync_students_from_upload(
            csv_bytes, remove_missing, update_fields=fields, ses=db
        )
    except Exception as e:
        raise HTTPException(400, str(e))
    return StudentImportResponse(added=added, updated=updated, removed=removed, errors=errors)


# ---------------------------------------------------------------------------
# Backup (pg_dump)
# ---------------------------------------------------------------------------

@router.get("/setup/backup")
def backup_database(request: Request, _: str = Depends(get_current_admin)):
    db_name = _current_db(request)
    if not db_name:
        raise HTTPException(400, "Keine aktive Datenbank ausgewählt")
    if not is_report_db_name(db_name) or db_name not in list_report_dbs():
        raise HTTPException(404, "Datenbank nicht gefunden")

    try:
        sql_bytes = backup_service.dump_bytes(db_name)
    except FileNotFoundError:
        raise HTTPException(500, "pg_dump nicht gefunden")
    except Exception as e:
        raise HTTPException(500, str(e))

    today = datetime.now().strftime("%Y%m%d")
    filename = f"{db_name}_{today}.sql"

    def iter_bytes():
        yield sql_bytes

    return StreamingResponse(
        iter_bytes(),
        media_type="text/plain",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
