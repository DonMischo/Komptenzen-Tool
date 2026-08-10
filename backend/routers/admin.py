# routers/admin.py — student list and PDF export via background task + polling
from __future__ import annotations

import asyncio
import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from db_helpers import get_students_by_class
from export import compile_one, prepare_export
from deps import get_current_admin, get_current_user, get_db
from schemas import (AdminStudentItem, CreateUserRequest, ExportPrepareRequest,
                     ExportPrepareResponse, UserOut, CompetenceSyncDiff)
from sync_competences import compute_diff, apply_full_sync, CompetenceSyncResult
import auth_pure

logger = logging.getLogger(__name__)
router = APIRouter()

# In-memory job store
# {job_id: {cl_dir, basenames, active_db, done: bool, results: list}}
_jobs: dict[str, dict] = {}


@router.get("/students", response_model=list[AdminStudentItem])
def list_students(
    class_name: str,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_user),
):
    students = get_students_by_class(class_name, db)
    return [
        AdminStudentItem(
            id=s.id,
            last_name=s.last_name,
            first_name=s.first_name,
            class_name=s.school_class.name if s.school_class else class_name,
        )
        for s in students
    ]


def _run_export(job_id: str) -> None:
    """Background task: compile all students and update _jobs in place."""
    job = _jobs.get(job_id)
    if not job:
        return

    cl_dir = Path(job["cl_dir"])
    basenames: list[str] = job["basenames"]
    reprint: str | None = job.get("reprint")

    # No DB access here: prepare_export already wrote every student's TeX files
    # in the request scope. compile_one only runs lualatex on those files.
    for base in basenames:
        if job.get("cancelled"):
            break
        pdf, err = compile_one(cl_dir, base, reprint)
        job["results"].append({
            "type": "progress",
            "basename": base,
            "success": err is None,
            "error": err,
            "index": len(job["results"]) + 1,
            "total": len(basenames),
        })

    job["done"] = True


@router.post("/export/prepare", response_model=ExportPrepareResponse)
def export_prepare(
    req: ExportPrepareRequest,
    background_tasks: BackgroundTasks,
    _: str = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not req.student_ids:
        raise HTTPException(400, "Keine Schüler ausgewählt")

    try:
        cl_dir, basenames, reprint = prepare_export(req.student_ids, req.classroom, db)
    except Exception as e:
        logger.exception("export_prepare failed")
        raise HTTPException(500, f"Export-Vorbereitung fehlgeschlagen: {e}")

    job_id = str(uuid.uuid4())
    _jobs[job_id] = {
        "cl_dir": str(cl_dir),
        "basenames": basenames,
        "reprint": reprint,
        "done": False,
        "cancelled": False,
        "results": [],
    }
    background_tasks.add_task(_run_export, job_id)
    return ExportPrepareResponse(job_id=job_id, cl_dir=str(cl_dir), total=len(basenames))


@router.get("/export/progress/{job_id}")
def export_progress(job_id: str, _: str = Depends(get_current_user)):
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Export-Job nicht gefunden")
    return {
        "done": job["done"],
        "total": len(job["basenames"]),
        "results": job["results"],
    }


@router.post("/export/cancel/{job_id}")
def export_cancel(job_id: str, _: str = Depends(get_current_user)):
    job = _jobs.get(job_id)
    if job:
        job["cancelled"] = True
    return {"ok": True}


# ---------------------------------------------------------------------------
# Competence data sync
# ---------------------------------------------------------------------------

def _to_schema(r: CompetenceSyncResult) -> CompetenceSyncDiff:
    return CompetenceSyncDiff(
        subjects_added=r.subjects_added,
        subjects_removed=r.subjects_removed,
        topics_added=r.topics_added,
        topics_removed=r.topics_removed,
        competences_added=r.competences_added,
        competences_removed=r.competences_removed,
        class_selections_lost=r.class_selections_lost,
        grades_lost=r.grades_lost,
        has_changes=r.has_changes,
        has_removals=r.has_removals,
    )


@router.get("/competence-sync/diff", response_model=CompetenceSyncDiff)
def competence_sync_diff(
    db: Session = Depends(get_db),
    _: str = Depends(get_current_admin),
):
    """Preview what a full competence-data sync would change."""
    result = compute_diff(db)
    return _to_schema(result)


@router.post("/competence-sync/apply", response_model=CompetenceSyncDiff)
def competence_sync_apply(
    db: Session = Depends(get_db),
    _: str = Depends(get_current_admin),
):
    """Apply full sync: add new, remove deleted subjects/topics/competences.
    Irreversible — confirm in the UI before calling."""
    result = apply_full_sync(db)
    return _to_schema(result)


# ---------------------------------------------------------------------------
# User management (admin only)
# ---------------------------------------------------------------------------

@router.get("/users", response_model=list[UserOut])
def list_users(_: str = Depends(get_current_admin)):
    return auth_pure.list_users()


@router.post("/users", status_code=201)
def create_user(body: CreateUserRequest, _: str = Depends(get_current_admin)):
    try:
        auth_pure.create_user(body.username, body.password, body.role)
    except IntegrityError:
        raise HTTPException(400, "Benutzername bereits vergeben")
    return {"ok": True}


@router.delete("/users/{username}")
def delete_user(username: str, current_user: str = Depends(get_current_admin)):
    if username == current_user:
        raise HTTPException(400, "Eigenen Account kann nicht gelöscht werden")
    if not auth_pure.delete_user(username):
        raise HTTPException(404, "Benutzer nicht gefunden")
    return {"ok": True}
