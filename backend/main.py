# main.py — FastAPI application factory
from __future__ import annotations

import asyncio
import logging
import os
logging.basicConfig(level=logging.INFO)

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import auth_pure
from routers import auth, setup, competences, students, stammdaten, admin, overview, backup, werkstatt_import
from migrations import run_migrations_all_report_dbs
logger = logging.getLogger(__name__)


async def _backup_loop() -> None:
    """Automatic daily backup pass over every report DB (once per day, if changed)."""
    import backup_service
    interval = float(os.environ.get("BACKUP_INTERVAL_HOURS", "24")) * 3600
    while True:
        try:
            result = await asyncio.to_thread(backup_service.run_all_backups)
            logger.info("Auto-backup: %s", result)
        except Exception:
            logger.exception("Auto-backup pass failed")
        await asyncio.sleep(interval)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure admin_users table exists in postgres DB at startup
    try:
        auth_pure._ensure_table()
        logger.info("auth_pure: admin_users table ready")
    except Exception:
        logger.exception("FATAL: could not create admin_users table — check POSTGRES_URL")
        raise

    # Run schema migrations on all existing report databases
    try:
        run_migrations_all_report_dbs()
    except Exception:
        logger.warning("Could not run migrations (DB may not be reachable yet)")

    # Start the automatic backup scheduler (disabled in tests via DISABLE_BACKUPS=1)
    backup_task = None
    if os.environ.get("DISABLE_BACKUPS") != "1":
        backup_task = asyncio.create_task(_backup_loop())

    yield

    if backup_task is not None:
        backup_task.cancel()
        try:
            await backup_task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="Kompetenzen-Tool API", version="1.0.0", lifespan=lifespan)

# CORS only needed in development (Next.js dev server on :3000, backend on :8000).
# In production the Next.js server proxies /api/* → backend, so no CORS needed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router,        prefix="/api/auth",       tags=["auth"])
app.include_router(setup.router,       prefix="/api",            tags=["setup"])
app.include_router(competences.router, prefix="/api",            tags=["competences"])
app.include_router(students.router,    prefix="/api/students",   tags=["students"])
app.include_router(stammdaten.router,  prefix="/api/stammdaten", tags=["stammdaten"])
app.include_router(admin.router,       prefix="/api/admin",      tags=["admin"])
app.include_router(werkstatt_import.router, prefix="/api/admin/werkstatt-import", tags=["werkstatt-import"])
app.include_router(overview.router,    prefix="/api/overview",   tags=["overview"])
app.include_router(overview.shared_router, prefix="/api/overview", tags=["overview"])
app.include_router(backup.router,      prefix="/api/backup",     tags=["backup"])


@app.get("/api/health")
def health():
    return {"status": "ok"}
