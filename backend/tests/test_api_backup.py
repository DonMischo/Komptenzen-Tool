"""test_api_backup.py — HTTP-layer tests for routers/backup.py.

backup_service functions and list_report_dbs are mocked so these run without
a live PostgreSQL or pg_dump/psql.
"""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

VALID_DB = "reports_2025_26_hj"


# ---------------------------------------------------------------------------
# POST /api/backup/run
# ---------------------------------------------------------------------------

class TestRunBackup:
    def test_creates_and_returns_filename(self, client):
        with (
            patch("routers.backup.list_report_dbs", return_value=[VALID_DB]),
            patch("backup_service.create_backup",
                  return_value=Path("/x/2026_hj_20260101T000000.sql")),
        ):
            r = client.post("/api/backup/run", headers={"x-active-db": VALID_DB})
        assert r.status_code == 200
        assert r.json() == {"db": VALID_DB, "created": "2026_hj_20260101T000000.sql"}

    def test_skipped_returns_null(self, client):
        with (
            patch("routers.backup.list_report_dbs", return_value=[VALID_DB]),
            patch("backup_service.create_backup", return_value=None),
        ):
            r = client.post("/api/backup/run", headers={"x-active-db": VALID_DB})
        assert r.status_code == 200
        assert r.json()["created"] is None

    def test_missing_header_400(self, client):
        with patch("routers.backup.list_report_dbs", return_value=[VALID_DB]):
            r = client.post("/api/backup/run")
        assert r.status_code == 400

    def test_unknown_db_404(self, client):
        with patch("routers.backup.list_report_dbs", return_value=[]):
            r = client.post("/api/backup/run", headers={"x-active-db": VALID_DB})
        assert r.status_code == 404


# ---------------------------------------------------------------------------
# GET /api/backup/list
# ---------------------------------------------------------------------------

class TestListBackups:
    def test_returns_dumps(self, client):
        dumps = [{"filename": "2026_hj_20260101T000000.sql",
                  "created": "2026-01-01T00:00:00", "size": 123}]
        with (
            patch("routers.backup.list_report_dbs", return_value=[VALID_DB]),
            patch("backup_service.list_dumps", return_value=dumps),
        ):
            r = client.get("/api/backup/list", params={"db": VALID_DB})
        assert r.status_code == 200
        body = r.json()
        assert body["db"] == VALID_DB
        assert body["dumps"][0]["size"] == 123

    def test_empty_ok(self, client):
        with (
            patch("routers.backup.list_report_dbs", return_value=[VALID_DB]),
            patch("backup_service.list_dumps", return_value=[]),
        ):
            r = client.get("/api/backup/list", params={"db": VALID_DB})
        assert r.status_code == 200
        assert r.json()["dumps"] == []


# ---------------------------------------------------------------------------
# GET /api/backup/download
# ---------------------------------------------------------------------------

class TestDownloadBackup:
    def test_streams_file(self, client, tmp_path):
        f = tmp_path / "2026_hj_20260101T000000.sql"
        f.write_bytes(b"-- dump contents")
        with (
            patch("routers.backup.list_report_dbs", return_value=[VALID_DB]),
            patch("backup_service._safe_dump_path", return_value=f),
        ):
            r = client.get("/api/backup/download",
                           params={"db": VALID_DB, "filename": f.name})
        assert r.status_code == 200
        assert r.content == b"-- dump contents"

    def test_missing_dump_404(self, client):
        with (
            patch("routers.backup.list_report_dbs", return_value=[VALID_DB]),
            patch("backup_service._safe_dump_path", side_effect=FileNotFoundError()),
        ):
            r = client.get("/api/backup/download",
                           params={"db": VALID_DB, "filename": "nope.sql"})
        assert r.status_code == 404


# ---------------------------------------------------------------------------
# POST /api/backup/restore
# ---------------------------------------------------------------------------

class TestRestoreBackup:
    def test_restores_ok(self, client):
        with (
            patch("routers.backup.list_report_dbs", return_value=[VALID_DB]),
            patch("backup_service.restore", return_value=None) as restore,
        ):
            r = client.post("/api/backup/restore",
                            json={"db": VALID_DB, "filename": "2026_hj_x.sql"})
        assert r.status_code == 200
        assert r.json()["ok"] is True
        restore.assert_called_once_with(VALID_DB, "2026_hj_x.sql")

    def test_unknown_db_404(self, client):
        with patch("routers.backup.list_report_dbs", return_value=[]):
            r = client.post("/api/backup/restore",
                            json={"db": VALID_DB, "filename": "x.sql"})
        assert r.status_code == 404

    def test_missing_dump_404(self, client):
        with (
            patch("routers.backup.list_report_dbs", return_value=[VALID_DB]),
            patch("backup_service.restore", side_effect=FileNotFoundError()),
        ):
            r = client.post("/api/backup/restore",
                            json={"db": VALID_DB, "filename": "gone.sql"})
        assert r.status_code == 404

    def test_failure_500(self, client):
        with (
            patch("routers.backup.list_report_dbs", return_value=[VALID_DB]),
            patch("backup_service.restore", side_effect=RuntimeError("boom")),
        ):
            r = client.post("/api/backup/restore",
                            json={"db": VALID_DB, "filename": "x.sql"})
        assert r.status_code == 500
