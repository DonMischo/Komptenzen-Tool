# db_schema.py
# -----------------------------------------------
from __future__ import annotations
import os
import re
import sys
import threading
from typing import Dict, List

from sqlalchemy import (create_engine, Column, Integer, String, Date, Boolean,
                        ForeignKey, UniqueConstraint, inspect, text)
from sqlalchemy.orm import declarative_base, relationship, Session
from competence_data import COMPETENCES, HJ_BLOCK, HJ_TOPICS, SUBJECTS as _SUBJECTS

from datetime import datetime
from time_functions import (
    get_school_year,
    fetch_halfyear_report_day,
    fetch_last_school_day,
)

# ---------------------------------------------------------------------------
# Connection helpers
# ---------------------------------------------------------------------------

def _pg_base_url() -> str:
    """
    Base PostgreSQL URL without a database name.
    Set env var POSTGRES_URL, e.g.:
        postgresql://user:password@localhost:5432
    Defaults to postgresql://localhost for local trusted connections.
    """
    url = os.environ.get("POSTGRES_URL", "postgresql://localhost")
    return url.rstrip("/")


def _make_engine(db_name: str):
    url = f"{_pg_base_url()}/{db_name}"
    return create_engine(url, echo=False, future=True)


ENGINE = _make_engine("postgres")  # maintenance DB; used only for CREATE/DROP DATABASE and as test fallback

# Database names reach connection URLs, SQL statements and pg_dump, so only
# characters that cannot change their meaning are accepted.
_REPORT_DB_RE = re.compile(r"reports_[A-Za-z0-9_-]{1,55}")


def is_report_db_name(name: str | None) -> bool:
    return bool(name) and _REPORT_DB_RE.fullmatch(name) is not None


def is_halbjahr(ses) -> bool:
    """True for a half-year database: it uses the HJ_BLOCK topics only."""
    return (ses.get_bind().url.database or "").lower().endswith("_hj")


Base = declarative_base()


# ---------------------------------------------------------------------------
# Engine registry
# ---------------------------------------------------------------------------
# One cached Engine per database name. Requests resolve their engine from the
# X-Active-DB header (see deps.get_db) instead of mutating a shared global, so
# two admins can work on different report DBs at the same time.

_engine_cache: dict = {}
_migrated: set[str] = set()
_engine_lock = threading.Lock()


def get_engine(db_name: str):
    """Return a cached Engine for db_name, creating it (and running pending
    migrations once) on first use. Thread-safe for concurrent requests."""
    with _engine_lock:
        eng = _engine_cache.get(db_name)
        if eng is None:
            eng = _make_engine(db_name)
            _engine_cache[db_name] = eng
        if db_name not in _migrated:
            _migrated.add(db_name)
            try:
                import migrations as _mig
                # render_as_string(hide_password=False): str(url) masks the
                # password as '***', which would break authentication.
                _mig.run_migrations(eng.url.render_as_string(hide_password=False))
            except Exception as exc:  # migrations are best-effort at first touch
                print(f"⚠️  migrations skipped for {db_name}: {exc}")
            if db_name.lower().endswith("_hj"):
                try:
                    _add_halbjahr_topics(eng)
                except Exception as exc:
                    _migrated.discard(db_name)  # try again on the next request
                    print(f"⚠️  Halbjahres-Themen fehlen in {db_name}: {exc}")
        return eng


def _add_halbjahr_topics(engine) -> None:
    """Half-year databases created before the HJ catalogue existed get its
    topics on first use. Only adds; nothing is changed or removed."""
    if not inspect(engine).has_table("topics"):
        return  # schema not initialised yet; init_db seeds everything
    with Session(engine) as ses:
        populate_from_dict(
            {s: {HJ_BLOCK: {t: [t] for t in topics}} for s, topics in HJ_TOPICS.items()}, ses)


def forget_engine(db_name: str) -> None:
    """Drop a cached engine and its pool (e.g. after the database is deleted)."""
    with _engine_lock:
        eng = _engine_cache.pop(db_name, None)
        _migrated.discard(db_name)
    if eng is not None:
        eng.dispose()


def switch_engine(db_name: str) -> None:
    """Point ENGINE (and dependent modules) at a different PostgreSQL database."""
    global ENGINE

    if ENGINE.url.database == db_name:
        return

    ENGINE = _make_engine(db_name)

    # propagate to all modules that imported ENGINE at load time
    for m in ("student_loader", "db_helpers", "export", "generate_test_data"):
        if m in sys.modules:
            sys.modules[m].ENGINE = ENGINE

    try:
        with ENGINE.connect() as conn:
            conn.execute(text("SELECT 1"))
        print(f"✅  ENGINE switched to {db_name}")
    except Exception as exc:
        print(f"❌  Could not connect to {db_name}: {exc}")
        raise

    # Run any pending schema migrations on the newly selected DB
    try:
        import migrations as _mig
        _mig.run_migrations(str(ENGINE.url))
    except Exception as exc:
        print(f"⚠️  migrations skipped for {db_name}: {exc}")


# ---------------------------------------------------------------------------
# PostgreSQL database management (list / create report databases)
# ---------------------------------------------------------------------------

def suggest_db_name(term: str) -> str:
    """Return a canonical DB name like 'reports_2025_26_hj'."""
    sy = get_school_year()           # "2025/2026"
    y1, y2 = sy.split("/")
    return f"reports_{y1}_{y2[2:]}_{term}"


def list_report_dbs() -> list[str]:
    """Return all PostgreSQL databases whose name starts with 'reports_'."""
    admin_url = f"{_pg_base_url()}/postgres"
    eng = create_engine(admin_url, future=True)
    try:
        with eng.connect() as conn:
            rows = conn.execute(text(
                "SELECT datname FROM pg_database "
                "WHERE datname LIKE 'reports_%' "
                "ORDER BY datname"
            ))
            return [r[0] for r in rows]
    finally:
        eng.dispose()


def create_report_db(db_name: str) -> None:
    """Create a new PostgreSQL database for a report period."""
    admin_url = f"{_pg_base_url()}/postgres"
    eng = create_engine(admin_url, isolation_level="AUTOCOMMIT", future=True)
    try:
        with eng.connect() as conn:
            conn.execute(text(f'CREATE DATABASE "{db_name}"'))
    finally:
        eng.dispose()


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

class SchoolYear(Base):
    __tablename__ = "school_years"

    id         = Column(Integer, primary_key=True)
    name       = Column(String, nullable=False)   # e.g. "2024/2025"
    endjahr    = Column(Boolean, default=False, nullable=False)
    report_day = Column(Date, nullable=True)

    __table_args__ = (UniqueConstraint("name", "endjahr", name="uq_school_year"),)


class Subject(Base):
    __tablename__ = "subjects"
    id   = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)

    topics        = relationship("Topic", back_populates="subject",
                                 cascade="all, delete-orphan")
    student_links = relationship("StudentSubject", back_populates="subject",
                                 cascade="all, delete-orphan")


class Topic(Base):
    __tablename__ = "topics"
    id         = Column(Integer, primary_key=True)
    name       = Column(String, nullable=False)
    block      = Column(String, nullable=False)   # "5/6", "7/8"
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)

    subject     = relationship("Subject", back_populates="topics")
    competences = relationship("Competence", back_populates="topic",
                               cascade="all, delete-orphan")
    grades      = relationship("Grade", back_populates="topic",
                               cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint("subject_id", "name", "block"),)


class Competence(Base):
    __tablename__ = "competences"
    id       = Column(Integer, primary_key=True)
    text     = Column(String, nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)

    topic = relationship("Topic", back_populates="competences")

    __table_args__ = (UniqueConstraint("topic_id", "text"),)


class SchoolClass(Base):
    __tablename__ = "classes"
    id   = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)


class ClassCompetence(Base):
    __tablename__ = "class_competence"
    class_id      = Column(Integer, ForeignKey("classes.id"), primary_key=True)
    competence_id = Column(Integer, ForeignKey("competences.id"), primary_key=True)
    selected      = Column(Boolean, default=False, nullable=False)

    school_class = relationship("SchoolClass")
    competence   = relationship("Competence")


class CustomCompetence(Base):
    __tablename__ = "custom_competences"

    id       = Column(Integer, primary_key=True)
    text     = Column(String, nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id"), nullable=False)
    class_id = Column(Integer, ForeignKey("classes.id"), nullable=False)

    topic = relationship("Topic", backref="customs")

    __table_args__ = (UniqueConstraint("class_id", "topic_id", "text"),)


class Student(Base):
    __tablename__ = "students"

    id         = Column(Integer, primary_key=True)
    last_name  = Column(String, nullable=False)
    first_name = Column(String, nullable=False)
    birthday   = Column(Date,   nullable=False)
    class_id   = Column(Integer, ForeignKey("classes.id"), nullable=False)

    school_class = relationship("SchoolClass", backref="students")

    days_absent_excused      = Column(Integer, default=0)
    days_absent_unexcused    = Column(Integer, default=0)
    lessons_absent_excused   = Column(Integer, default=0)
    lessons_absent_unexcused = Column(Integer, default=0)

    report_text = Column(String, default="")
    remarks     = Column(String, default="")
    lb = Column(Boolean, default=False)
    gb = Column(Boolean, default=False)

    grades   = relationship("Grade", back_populates="student",
                            cascade="all, delete-orphan")
    subjects = relationship("StudentSubject", back_populates="student",
                            cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint("last_name", "first_name", "birthday"),)

    def __repr__(self) -> str:
        return f"<Student {self.last_name}, {self.first_name} ({self.school_class.name})>"


class StudentSubject(Base):
    __tablename__ = "student_subject"

    id         = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    niveau     = Column(String, nullable=True)

    student = relationship("Student", back_populates="subjects")
    subject = relationship("Subject", back_populates="student_links")

    __table_args__ = (UniqueConstraint("student_id", "subject_id"),)


class AdminUser(Base):
    __tablename__ = "admin_users"
    id            = Column(Integer, primary_key=True)
    username      = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)


class Grade(Base):
    __tablename__ = "grades"
    id         = Column(Integer, primary_key=True)
    value      = Column(String, nullable=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    topic_id   = Column(Integer, ForeignKey("topics.id"),   nullable=False)

    student = relationship("Student", back_populates="grades")
    topic   = relationship("Topic",   back_populates="grades")

    __table_args__ = (
        UniqueConstraint("student_id", "topic_id", name="uq_grade_student_topic"),
    )


# ---------------------------------------------------------------------------
# Default data helpers
# ---------------------------------------------------------------------------

DEFAULT_CLASSES = [
    "5a", "5b", "5c",
    "6a", "6b", "6c",
    "7a", "7b", "7c",
]


def ensure_default_classes(engine=None) -> None:
    engine = engine or ENGINE
    with Session(engine) as ses:
        existing = {c.name for c in ses.query(SchoolClass)}
        for cname in DEFAULT_CLASSES:
            if cname not in existing:
                ses.add(SchoolClass(name=cname))
        ses.commit()


def ensure_school_year_entry(engine=None) -> None:
    """
    Adds/updates a SchoolYear row matching the given database name.
    Reads hj/ej suffix from the PostgreSQL database name, e.g. 'reports_2025_26_hj'.
    """
    engine = engine or ENGINE
    db_name = (engine.url.database or "").lower()
    suffix  = db_name[-2:]   # "hj" | "ej"
    is_ej   = suffix == "ej"

    rep_str  = (
        fetch_last_school_day()
        if is_ej
        else fetch_halfyear_report_day()
    )
    rep_date = datetime.strptime(rep_str, "%d.%m.%Y").date()

    with Session(engine) as ses:
        sy = (
            ses.query(SchoolYear)
               .filter_by(name=get_school_year(), endjahr=is_ej)
               .first()
        )
        if sy is None:
            ses.add(SchoolYear(
                name=get_school_year(),
                endjahr=is_ej,
                report_day=rep_date,
            ))
        elif sy.report_day is None:     # keep a day that was set by hand
            sy.report_day = rep_date
        ses.commit()


def populate_from_dict(comp_dict: Dict, session: Session) -> None:
    """Insert subjects / topics / competences from COMPETENCES dict (idempotent)."""
    for subj, blocks in comp_dict.items():
        subj_obj = session.query(Subject).filter_by(name=subj).first()
        if not subj_obj:
            subj_obj = Subject(name=subj)
            session.add(subj_obj)

        for block, topics in blocks.items():
            for topic, comp_list in topics.items():
                topic_obj = (
                    session.query(Topic)
                    .filter_by(subject=subj_obj, name=topic, block=block)
                    .first()
                )
                if not topic_obj:
                    topic_obj = Topic(name=topic, block=block, subject=subj_obj)
                    session.add(topic_obj)

                existing = {c.text for c in topic_obj.competences}
                for comp in comp_list:
                    if comp not in existing:
                        topic_obj.competences.append(Competence(text=comp))

    session.commit()


def init_db(drop: bool = False, *, populate: bool = True,
            engine=None, db_name: str | None = None) -> None:
    """
    Create (and optionally drop) the schema in the target database.

    Target resolution: explicit `engine`, else `get_engine(db_name)`, else the
    module ENGINE (used by unit tests). Refuses to build the report schema in
    the 'postgres' maintenance DB. Safe to call repeatedly – create_all /
    drop_all are idempotent.
    """
    if engine is None:
        engine = get_engine(db_name) if db_name else ENGINE

    if (engine.url.database or "") == "postgres":
        raise RuntimeError(
            "init_db abgelehnt: Report-Schema darf nicht in der Wartungs-DB 'postgres' angelegt werden"
        )

    if drop:
        Base.metadata.drop_all(engine)

    Base.metadata.create_all(engine)
    ensure_default_classes(engine)

    try:
        ensure_school_year_entry(engine)
    except Exception as e:
        # Holiday fetching can fail (no internet, timeout) — not fatal.
        # The report day can be set manually in the Admin UI.
        print(f"⚠️  Schuljahr-Eintrag übersprungen: {e}")

    if populate:
        with Session(engine) as ses:
            populate_from_dict(COMPETENCES, ses)
            # Ensure every SUBJECTS entry has a Subject row (e.g. Lebenspraxis has no competences)
            for name in _SUBJECTS:
                if not ses.query(Subject).filter_by(name=name).first():
                    ses.add(Subject(name=name))
            ses.commit()

    print(f"✅  Schema{' + Daten' if populate else ''} OK für {engine.url.database}")
