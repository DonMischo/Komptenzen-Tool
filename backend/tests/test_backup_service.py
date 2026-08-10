"""test_backup_service.py — unit tests for backup_service.py.

Covers:
- folder_for: report-DB → folder name mapping, fallback sanitising
- _parse_ts: timestamp extraction from dump filenames
- retention_keep: the grandfather-father-son policy (30d / first-of-month /
  last-7-always / 12-year cutoff)
- prune: applies retention to real files on disk
- create_backup: once-per-day + unchanged-skip logic, force override
- restore: drop/recreate + psql, error + path-traversal handling
"""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

import backup_service


# ---------------------------------------------------------------------------
# folder_for
# ---------------------------------------------------------------------------

class TestFolderFor:
    def test_hj(self):
        assert backup_service.folder_for("reports_2025_26_hj") == "2026_hj"

    def test_ej(self):
        assert backup_service.folder_for("reports_2025_26_ej") == "2026_ej"

    def test_other_year(self):
        assert backup_service.folder_for("reports_2030_31_ej") == "2031_ej"

    def test_unexpected_name_sanitised(self):
        assert backup_service.folder_for("weird/name") == "weird_name"


# ---------------------------------------------------------------------------
# _parse_ts
# ---------------------------------------------------------------------------

class TestParseTs:
    def test_valid(self):
        assert backup_service._parse_ts("2026_hj_20260810T030500.sql") == datetime(2026, 8, 10, 3, 5, 0)

    def test_no_timestamp(self):
        assert backup_service._parse_ts("random.sql") is None


# ---------------------------------------------------------------------------
# retention_keep
# ---------------------------------------------------------------------------

class TestRetentionKeep:
    NOW = datetime(2026, 6, 15, 12, 0, 0)

    def test_last_seven_always_kept(self):
        # 10 dumps on distinct days within one old month (>30 days ago).
        base = datetime(2020, 1, 1)
        dates = [base + timedelta(days=i) for i in range(10)]  # 2020-01-01 .. 2020-01-10
        keep = backup_service.retention_keep(dates, now=self.NOW)
        # first-of-month (index 0) + the 7 most recent (indices 3..9)
        assert keep == {0, 3, 4, 5, 6, 7, 8, 9}

    def test_recent_within_30_days_kept(self):
        dates = [self.NOW - timedelta(days=d) for d in (40, 20, 10, 5, 1)]
        dates.sort()
        keep = backup_service.retention_keep(dates, now=self.NOW)
        # everything <= 30 days is kept; here only the 40-day-old one is old,
        # but with <=7 dumps the last-7 rule keeps it too.
        assert keep == {0, 1, 2, 3, 4}

    def test_twelve_year_cutoff_deletes_old_non_recent(self):
        old = datetime(2010, 1, 1)                       # ~16 years before NOW
        recent = [datetime(2026, 6, d) for d in range(1, 9)]  # 8 recent dumps
        dates = [old, *recent]
        keep = backup_service.retention_keep(dates, now=self.NOW)
        assert 0 not in keep                              # the 2010 dump is dropped
        assert keep == set(range(1, 9))

    def test_last_seven_overrides_twelve_year(self):
        # Only 5 dumps, all older than 12 years — last-7 keeps them all.
        dates = [datetime(2005, 1, d) for d in range(1, 6)]
        keep = backup_service.retention_keep(dates, now=self.NOW)
        assert keep == {0, 1, 2, 3, 4}

    def test_empty(self):
        assert backup_service.retention_keep([], now=self.NOW) == set()


# ---------------------------------------------------------------------------
# prune (real files)
# ---------------------------------------------------------------------------

@pytest.fixture
def dump_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(backup_service, "DUMP_DIR", tmp_path)
    return tmp_path


def _write_dump(dump_dir: Path, db: str, dt: datetime, content: bytes = b"x") -> Path:
    folder = dump_dir / backup_service.folder_for(db)
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / f"{backup_service.folder_for(db)}_{dt.strftime(backup_service.TS_FMT)}.sql"
    p.write_bytes(content)
    return p


class TestPrune:
    DB = "reports_2025_26_hj"
    NOW = datetime(2026, 6, 15, 12, 0, 0)

    def test_deletes_mid_month_old_dumps(self, dump_dir):
        # 10 dumps in one old month → keep first-of-month + last-7, delete 1,2
        for i in range(10):
            _write_dump(dump_dir, self.DB, datetime(2020, 1, 1) + timedelta(days=i))
        deleted = backup_service.prune(self.DB, now=self.NOW)
        remaining = sorted(p.name for p, _ in backup_service._dump_paths(self.DB))
        assert len(deleted) == 2
        assert len(remaining) == 8

    def test_no_dumps(self, dump_dir):
        assert backup_service.prune(self.DB, now=self.NOW) == []


# ---------------------------------------------------------------------------
# create_backup (skip logic)
# ---------------------------------------------------------------------------

class TestCreateBackup:
    DB = "reports_2025_26_hj"

    def test_first_backup_created(self, dump_dir):
        with patch.object(backup_service, "dump_bytes", return_value=b"DATA1"):
            path = backup_service.create_backup(self.DB, now=datetime(2026, 6, 1, 3, 0))
        assert path is not None and path.exists()

    def test_same_day_skipped(self, dump_dir):
        with patch.object(backup_service, "dump_bytes", return_value=b"DATA1"):
            backup_service.create_backup(self.DB, now=datetime(2026, 6, 1, 3, 0))
            again = backup_service.create_backup(self.DB, now=datetime(2026, 6, 1, 9, 0))
        assert again is None

    def test_unchanged_next_day_skipped(self, dump_dir):
        with patch.object(backup_service, "dump_bytes", return_value=b"SAME"):
            backup_service.create_backup(self.DB, now=datetime(2026, 6, 1, 3, 0))
            nxt = backup_service.create_backup(self.DB, now=datetime(2026, 6, 2, 3, 0))
        assert nxt is None

    def test_changed_next_day_created(self, dump_dir):
        with patch.object(backup_service, "dump_bytes", return_value=b"DATA1"):
            backup_service.create_backup(self.DB, now=datetime(2026, 6, 1, 3, 0))
        with patch.object(backup_service, "dump_bytes", return_value=b"DATA2"):
            nxt = backup_service.create_backup(self.DB, now=datetime(2026, 6, 2, 3, 0))
        assert nxt is not None

    def test_force_writes_even_if_unchanged_same_day(self, dump_dir):
        with patch.object(backup_service, "dump_bytes", return_value=b"SAME"):
            backup_service.create_backup(self.DB, now=datetime(2026, 6, 1, 3, 0))
            forced = backup_service.create_backup(self.DB, force=True, now=datetime(2026, 6, 1, 4, 0))
        assert forced is not None


# ---------------------------------------------------------------------------
# restore
# ---------------------------------------------------------------------------

class TestRestore:
    DB = "reports_2025_26_hj"

    def _seed_dump(self, dump_dir) -> str:
        p = _write_dump(dump_dir, self.DB, datetime(2026, 6, 1, 3, 0), content=b"-- sql")
        return p.name

    def test_success_runs_drop_create_and_psql(self, dump_dir):
        filename = self._seed_dump(dump_dir)
        fake_conn = MagicMock()
        fake_engine = MagicMock()
        fake_engine.connect.return_value.__enter__ = lambda s: fake_conn
        fake_engine.connect.return_value.__exit__ = MagicMock(return_value=False)
        with (
            patch.object(backup_service, "create_engine", return_value=fake_engine),
            patch.object(backup_service, "forget_engine") as forget,
            patch("backup_service.subprocess.run",
                  return_value=MagicMock(returncode=0, stderr=b"")) as run,
        ):
            backup_service.restore(self.DB, filename)
        # DROP + CREATE issued, psql invoked with the dump path
        assert fake_conn.execute.call_count >= 3
        cmd = run.call_args.args[0]
        assert cmd[0] == "psql" and cmd[-1].endswith(filename)
        assert forget.called

    def test_psql_failure_raises(self, dump_dir):
        filename = self._seed_dump(dump_dir)
        fake_engine = MagicMock()
        fake_engine.connect.return_value.__enter__ = lambda s: MagicMock()
        fake_engine.connect.return_value.__exit__ = MagicMock(return_value=False)
        with (
            patch.object(backup_service, "create_engine", return_value=fake_engine),
            patch.object(backup_service, "forget_engine"),
            patch("backup_service.subprocess.run",
                  return_value=MagicMock(returncode=1, stderr=b"boom")),
        ):
            with pytest.raises(RuntimeError, match="psql restore"):
                backup_service.restore(self.DB, filename)

    def test_traversal_rejected(self, dump_dir):
        with pytest.raises(ValueError):
            backup_service.restore(self.DB, "../../etc/passwd")

    def test_missing_file_raises(self, dump_dir):
        with pytest.raises(FileNotFoundError):
            backup_service.restore(self.DB, "2026_hj_20990101T000000.sql")
