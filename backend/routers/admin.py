# routers/admin.py — student list and PDF export via background task + polling
from __future__ import annotations

import asyncio
import logging
import multiprocessing
import os
import threading
import time
import uuid
from concurrent.futures import BrokenExecutor, ProcessPoolExecutor, as_completed
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from db_helpers import get_students_by_class
from export import compile_one, prepare_export
from deps import get_current_admin, get_db
from schemas import (AdminStudentItem, CreateUserRequest, ExportPrepareRequest,
                     ExportPrepareResponse, UserOut, CompetenceSyncDiff)
from sync_competences import compute_diff, apply_full_sync, CompetenceSyncResult
import auth_pure

logger = logging.getLogger(__name__)
router = APIRouter()

# In-memory job store
# {job_id: {cl_dir, basenames, engine, done: bool, results: list}}
_jobs: dict[str, dict] = {}
_KEEP_FINISHED_JOBS = 20


def _prune_jobs() -> None:
    finished = [job_id for job_id, job in _jobs.items() if job["done"]]
    for job_id in finished[:-_KEEP_FINISHED_JOBS]:
        _jobs.pop(job_id, None)

# PDF builds run in worker processes: WeasyPrint is pure Python and would block
# the API (GIL) if it ran in this process, and several cores can work in
# parallel. The pool is kept alive so fonts/imports stay warm between exports.
_pool: ProcessPoolExecutor | None = None
_pool_lock = threading.Lock()


def _workers() -> int:
    """PDF_WORKERS, default = usable CPU cores (max 4). 0 = build in-process."""
    configured = os.environ.get("PDF_WORKERS", "").strip()
    if configured:
        return max(0, int(configured))
    usable = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()
    return min(usable or 1, 4)


def _get_pool() -> ProcessPoolExecutor:
    global _pool
    with _pool_lock:
        if _pool is None:
            _pool = ProcessPoolExecutor(max_workers=_workers(),
                                        mp_context=multiprocessing.get_context("spawn"))
        return _pool


def _discard_pool() -> None:
    """A worker that dies (e.g. out of memory) breaks the whole pool."""
    global _pool
    with _pool_lock:
        pool, _pool = _pool, None
    if pool:
        pool.shutdown(wait=False, cancel_futures=True)


@router.get("/students", response_model=list[AdminStudentItem])
def list_students(
    class_name: str,
    db: Session = Depends(get_db),
    _: str = Depends(get_current_admin),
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
    """Background task: build all PDFs and update _jobs in place."""
    job = _jobs.get(job_id)
    if not job:
        return

    cl_dir = Path(job["cl_dir"])
    basenames: list[str] = job["basenames"]
    reprint: str | None = job.get("reprint")
    engine: str = job["engine"]

    def record(base: str, err: str | None, warning: str | None = None) -> None:
        job["results"].append({
            "type": "progress",
            "basename": base,
            "success": err is None,
            "error": err,
            "warning": warning,
            "index": len(job["results"]) + 1,
            "total": len(basenames),
        })

    # No DB access here: prepare_export already wrote every student's input
    # files in the request scope.
    try:
        if _workers() == 0:
            for base in basenames:
                if job["cancelled"]:
                    break
                record(base, *compile_one(cl_dir, base, reprint, engine)[1:])
            return

        pool = _get_pool()
        futures = {pool.submit(compile_one, cl_dir, base, reprint, engine): base
                   for base in basenames}
        for future in as_completed(futures):
            if job["cancelled"]:
                for pending in futures:
                    pending.cancel()
                break
            try:
                record(futures[future], *future.result()[1:])
            except Exception as e:
                logger.exception("PDF worker failed")
                record(futures[future], f"PDF-Prozess abgebrochen: {e}")
                if isinstance(e, BrokenExecutor):
                    _discard_pool()
    except Exception:
        logger.exception("export job %s failed", job_id)
        _discard_pool()
    finally:
        job["duration_seconds"] = round(time.monotonic() - job["started"], 1)
        job["done"] = True


@router.post("/export/prepare", response_model=ExportPrepareResponse)
def export_prepare(
    req: ExportPrepareRequest,
    background_tasks: BackgroundTasks,
    _: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if not req.student_ids:
        raise HTTPException(400, "Keine Schüler ausgewählt")

    started = time.monotonic()
    try:
        cl_dir, basenames, reprint = prepare_export(req.student_ids, req.classroom, db, req.engine)
    except Exception as e:
        logger.exception("export_prepare failed")
        raise HTTPException(500, f"Export-Vorbereitung fehlgeschlagen: {e}")

    job_id = str(uuid.uuid4())
    _prune_jobs()
    _jobs[job_id] = {
        "cl_dir": str(cl_dir),
        "basenames": basenames,
        "reprint": reprint,
        "engine": req.engine,
        "done": False,
        "cancelled": False,
        "results": [],
        "started": started,
        "duration_seconds": None,
    }
    background_tasks.add_task(_run_export, job_id)
    return ExportPrepareResponse(job_id=job_id, cl_dir=str(cl_dir), total=len(basenames))


@router.get("/export/progress/{job_id}")
def export_progress(job_id: str, _: str = Depends(get_current_admin)):
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Export-Job nicht gefunden")
    return {
        "done": job["done"],
        "total": len(job["basenames"]),
        "results": job["results"],
        "duration_seconds": job["duration_seconds"],
    }


@router.post("/export/cancel/{job_id}")
def export_cancel(job_id: str, _: str = Depends(get_current_admin)):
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
        custom_competences_lost=r.custom_competences_lost,
        niveaus_lost=r.niveaus_lost,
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
