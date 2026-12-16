# db_helpers.py
# -------------------------------------------------------------------
"""
Datenbank-Helper für das Kompetenzen-Tool (SQLAlchemy ≥ 2.0).
"""

from __future__ import annotations
from typing import List, Optional, Tuple

from sqlalchemy import select, update, delete, distinct, func, union
from sqlalchemy.orm import Session

import pandas as pd
import numpy as np

from db_schema import (
    ENGINE, Subject, Topic, Competence, SchoolClass, ClassCompetence,
    CustomCompetence, Student, StudentSubject, Grade, is_halbjahr,
)
from competence_data import HJ_BLOCK, HJ_EDITABLE, HJ_ONLY_SUBJECTS, HJ_SPARE_ROWS


def term_topics(ses: Session):
    """SQL condition: only the topics of this database's term."""
    return (Topic.block == HJ_BLOCK) if is_halbjahr(ses) else (Topic.block != HJ_BLOCK)


# -------------------------------------------------------------------
class _AutoSes:
    """Use the caller-provided session if given; otherwise open a short-lived
    session on `engine` (defaulting to this module's ENGINE) and close it on
    exit. `engine` lets other modules fall back to *their* module-global
    ENGINE (which their unit tests patch), not db_helpers'."""
    def __init__(self, ses: Session | None = None, engine=None):
        self._ext = ses
        self._engine = engine
        self.ses: Session | None = None

    def __enter__(self) -> Session:
        if self._ext is not None:
            self.ses = self._ext
            return self.ses
        self.ses = Session(self._engine or ENGINE)
        return self.ses

    def __exit__(self, exc_type, exc, tb):
        if self._ext is None and self.ses is not None:
            self.ses.close()

# -------------------------------------------------------------------
def _clean_grade(val) -> str:
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val).strip()

def _get_or_create_class(ses: Session, name: str) -> SchoolClass:
    stmt = select(SchoolClass).where(SchoolClass.name == name.strip())
    obj = ses.scalars(stmt).first()
    if obj is None:
        obj = SchoolClass(name=name.strip())
        ses.add(obj)
        ses.flush()
    return obj

def _get_or_create_class_id(name: str, ses: Session) -> int:
    return _get_or_create_class(ses, name).id

def _get_subject_id(name: str, ses: Session) -> Optional[int]:
    return ses.scalar(select(Subject.id).where(Subject.name == name.strip()))

def _get_topic_id(subject_id: int, topic_name: str, ses: Session) -> Optional[int]:
    return ses.scalar(
        select(Topic.id).where(
            (Topic.subject_id == subject_id) & (Topic.name == topic_name.strip())
        )
    )

# -------------------------------------------------------------------
def get_classes(ses: Session | None = None) -> list[str]:
    close = False
    if ses is None:
        ses, close = Session(ENGINE), True
    names = list(ses.scalars(select(SchoolClass.name).order_by(SchoolClass.name)))
    if close:
        ses.close()
    return names

def get_students_by_class(class_name: str, ses: Session) -> list[Student]:
    cls = _get_or_create_class(ses, class_name)
    return list(ses.scalars(
        select(Student)
        .where(Student.class_id == cls.id)
        .order_by(Student.last_name, Student.first_name)
    ))

def hj_rows(subject: str, ses: Session, class_name: str | None = None) -> list[tuple[Topic, str]]:
    """The Halbjahr rows of a class as (topic, printed text): the fixed rows,
    reworded where the class has its own text, plus the spare rows it filled."""
    topics = list(ses.scalars(
        select(Topic).join(Subject)
        .where(Subject.name == subject, Topic.block == HJ_BLOCK)
        .order_by(Topic.id)
    ))
    texts: dict[int, str] = {}
    if class_name:
        texts = dict(ses.execute(
            select(CustomCompetence.topic_id, CustomCompetence.text)
            .join(SchoolClass, CustomCompetence.class_id == SchoolClass.id)
            .where(SchoolClass.name == class_name,
                   CustomCompetence.topic_id.in_([t.id for t in topics]))
        ).all())
    return [(t, texts.get(t.id, t.name)) for t in topics
            if t.id in texts or t.name not in HJ_SPARE_ROWS]

def get_topics_by_subject(subject: str, ses: Session, class_name: str | None = None) -> list[Topic]:
    if is_halbjahr(ses):
        # Fixed rows of the Halbjahreszeugnis: no selection needed.
        return [topic for topic, _ in hj_rows(subject, ses, class_name)]
    if class_name:
        # Topics with at least one selected competence OR a custom competence for this class.
        cl = _get_or_create_class(ses, class_name)
        selected_ids = (
            select(Topic.id)
            .join(Competence, Topic.id == Competence.topic_id)
            .join(ClassCompetence,
                  (ClassCompetence.class_id == cl.id)
                  & (ClassCompetence.competence_id == Competence.id)
                  & (ClassCompetence.selected.is_(True)))
        )
        custom_ids = (
            select(CustomCompetence.topic_id)
            .where(CustomCompetence.class_id == cl.id)
        )
        active_topic_ids = union(selected_ids, custom_ids)
        stmt = (
            select(Topic).join(Subject)
            .where(Subject.name == subject)
            .where(Topic.id.in_(active_topic_ids), term_topics(ses))
            .order_by(Topic.block, Topic.name)
        )
    else:
        stmt = (
            select(Topic).join(Subject)
            .where(Subject.name == subject, term_topics(ses))
            .order_by(Topic.block, Topic.name)
        )
    return list(ses.scalars(stmt))

def get_subjects(ses: Session | None = None) -> List[str]:
    with _AutoSes(ses) as ses:
        names = ses.scalars(select(Subject.name).order_by(Subject.name))
        if is_halbjahr(ses):
            return list(names)
        return [n for n in names if n not in HJ_ONLY_SUBJECTS]

def get_blocks(subject: str, ses: Session | None = None) -> List[str]:
    with _AutoSes(ses) as ses:
        return list(ses.scalars(
            select(Topic.block).join(Subject, Topic.subject_id == Subject.id)
            .where(Subject.name == subject, term_topics(ses)).distinct().order_by(Topic.block)
        ))

def load_topic_rows(class_name: str, subject: str, block: str, ses: Session | None = None) -> List[Tuple[int, str, str, bool]]:
    with _AutoSes(ses) as ses:
        school_class = _get_or_create_class(ses, class_name)
        stmt = (
            select(Competence.id, Topic.name, Competence.text, ClassCompetence.selected)
            .join(Topic, Competence.topic_id == Topic.id)
            .join(Subject, Topic.subject_id == Subject.id)
            .outerjoin(ClassCompetence,
                       (ClassCompetence.class_id == school_class.id)
                       & (ClassCompetence.competence_id == Competence.id))
            .where(Subject.name == subject, Topic.block == block)
            .order_by(Topic.id if block == HJ_BLOCK else Topic.name, Competence.text)
        )
        rows = ses.execute(stmt).all()
        fixed = is_halbjahr(ses)  # Halbjahr rows are always selected
    return [(cid, topic, text, fixed or bool(sel)) for cid, topic, text, sel in rows]

def save_selections(class_name: str, changes: List[Tuple[int, bool]], ses: Session | None = None) -> None:
    if not changes:
        return
    with _AutoSes(ses) as ses:
        cl = _get_or_create_class(ses, class_name)
        for comp_id, is_sel in changes:
            link = ses.scalars(
                select(ClassCompetence).where(
                    (ClassCompetence.class_id == cl.id)
                    & (ClassCompetence.competence_id == comp_id)
                )
            ).first()
            if link:
                link.selected = is_sel
            else:
                ses.add(ClassCompetence(class_id=cl.id, competence_id=comp_id, selected=is_sel))
        ses.commit()

def toggle_topic(class_name: str, topic_id: int, value: bool, ses: Session | None = None) -> None:
    with _AutoSes(ses) as ses:
        cl = _get_or_create_class(ses, class_name)
        comp_ids = [cid for (cid,) in ses.execute(
            select(Competence.id).where(Competence.topic_id == topic_id)
        )]
        ses.execute(
            update(ClassCompetence)
            .where((ClassCompetence.class_id == cl.id)
                   & (ClassCompetence.competence_id.in_(comp_ids)))
            .values(selected=value)
        )
        existing = {cid for (cid,) in ses.execute(
            select(ClassCompetence.competence_id)
            .where((ClassCompetence.class_id == cl.id)
                   & (ClassCompetence.competence_id.in_(comp_ids)))
        )}
        ses.add_all(
            ClassCompetence(class_id=cl.id, competence_id=cid, selected=value)
            for cid in comp_ids if cid not in existing
        )
        ses.commit()

# -----------------------------------------------------------
def get_niveau(student_id: int, subject_id: int, ses: Session) -> str:
    return ses.scalar(
        select(StudentSubject.niveau).where(
            (StudentSubject.student_id == student_id)
            & (StudentSubject.subject_id == subject_id)
        )
    ) or ""

def set_niveau(student_id: int, subject_id: int, niveau: str, ses: Session):
    link = ses.scalars(
        select(StudentSubject).where(
            (StudentSubject.student_id == student_id)
            & (StudentSubject.subject_id == subject_id)
        )
    ).first()
    if link is None:
        ses.add(StudentSubject(student_id=student_id, subject_id=subject_id, niveau=niveau.strip()))
    else:
        link.niveau = niveau.strip()
    ses.commit()

def sync_competences_to_parallel(source_class: str, target_classes: list[str] | None = None,
                                 ses: Session | None = None, subject: str | None = None) -> list[str]:
    """Copy ClassCompetence selections from source_class to every class in the
    same school year (same leading digit, e.g. 7a → 7b, 7c); only those of
    `subject` when one is given."""
    year = next((ch for ch in source_class if ch.isdigit()), None)
    if not year:
        return []
    with _AutoSes(ses) as ses:
        src = _get_or_create_class(ses, source_class)
        all_in_year = [
            c for c in ses.scalars(select(SchoolClass)).all()
            if c.id != src.id and any(ch == year and ch.isdigit() for ch in c.name)
        ]
        if target_classes is not None:
            parallel = [c for c in all_in_year if c.name in target_classes]
        else:
            parallel = all_in_year
        if not parallel:
            return []
        stmt = select(ClassCompetence).where(ClassCompetence.class_id == src.id)
        if subject:
            stmt = stmt.where(ClassCompetence.competence_id.in_(
                select(Competence.id)
                .join(Topic, Competence.topic_id == Topic.id)
                .join(Subject, Topic.subject_id == Subject.id)
                .where(Subject.name == subject)
            ))
        source_links = ses.scalars(stmt).all()
        for target in parallel:
            existing = {
                cc.competence_id: cc
                for cc in ses.scalars(
                    select(ClassCompetence).where(ClassCompetence.class_id == target.id)
                ).all()
            }
            for sl in source_links:
                if sl.competence_id in existing:
                    existing[sl.competence_id].selected = sl.selected
                else:
                    ses.add(ClassCompetence(
                        class_id=target.id,
                        competence_id=sl.competence_id,
                        selected=sl.selected,
                    ))
        ses.commit()
        return [c.name for c in parallel]


# -------------------------------------------------------------------
def get_custom_competences(class_id: int, topic_id: int, ses: Session) -> List[CustomCompetence]:
    return list(ses.scalars(
        select(CustomCompetence)
        .where((CustomCompetence.class_id == class_id) & (CustomCompetence.topic_id == topic_id))
        .order_by(CustomCompetence.id)
    ))

def add_custom_competence(class_id: int, topic_id: int, text: str, ses: Session) -> CustomCompetence:
    topic = ses.get(Topic, topic_id)
    comp = None
    if topic is not None and topic.block == HJ_BLOCK:
        # Here the text is the row itself: one per class and row.
        if topic.subject.name not in HJ_EDITABLE or not text.strip():
            raise ValueError("Diese Zeile kann nicht geändert werden.")
        comp = ses.scalars(select(CustomCompetence).filter_by(class_id=class_id, topic_id=topic_id)).first()
    if comp is None:
        comp = CustomCompetence(class_id=class_id, topic_id=topic_id)
    comp.text = text.strip()
    ses.add(comp)
    ses.commit()
    return comp

def delete_custom_competence(comp_id: int, ses: Session):
    comp = ses.get(CustomCompetence, comp_id)
    if comp:
        topic = ses.get(Topic, comp.topic_id)
        if topic is not None and topic.block == HJ_BLOCK and topic.name in HJ_SPARE_ROWS:
            # The row disappears: its grades must not show up under a later text.
            pupils = select(Student.id).where(Student.class_id == comp.class_id)
            ses.execute(delete(Grade).where(Grade.topic_id == topic.id, Grade.student_id.in_(pupils)))
        ses.delete(comp)
        ses.commit()

# -------------------------------------------------------------------
def fetch_grade_matrix(students: List[Student], topics: List[Topic], subject_name: str, ses: Session) -> pd.DataFrame:
    subj_id = ses.scalar(select(Subject.id).where(Subject.name == subject_name))
    if subj_id is None:
        raise ValueError(f"Subject '{subject_name}' not found")

    grade_rows = (
        ses.query(Grade.student_id, Grade.topic_id, Grade.value)
           .filter(Grade.student_id.in_([s.id for s in students]),
                   Grade.topic_id.in_([t.id for t in topics]))
           .all()
    )
    gmap = {(sid, tid): val for sid, tid, val in grade_rows}

    rows = []
    for stu in students:
        row = {"Nachname": stu.last_name, "Vorname": stu.first_name,
               "Niveau": get_niveau(stu.id, subj_id, ses)}
        for tp in topics:
            row[str(tp.id)] = gmap.get((stu.id, tp.id), "")
        rows.append(row)
    return pd.DataFrame(rows)


def persist_grade_matrix(class_name: str, subject_name: str, df: "pd.DataFrame", ses: Session) -> None:
    """Write one subject's grade table. Only what the frame contains is touched:
    a missing value leaves the stored one, an empty string clears it. Rows are
    matched by "student_id" when present, else by name."""
    cl = _get_or_create_class(ses, class_name)
    by_id = {s.id: s for s in cl.students}
    by_name = {(s.last_name, s.first_name): s for s in cl.students}
    subj = ses.query(Subject).filter_by(name=subject_name).first()
    if subj is None:
        return
    # Topics of different blocks with the same name are shown as one column.
    halbjahr = is_halbjahr(ses)
    topic_name = {t.id: t.name for t in subj.topics if (t.block == HJ_BLOCK) == halbjahr}
    same_name: dict[str, list[int]] = {}
    for tid, name in topic_name.items():
        same_name.setdefault(name, []).append(tid)

    for _, row in df.iterrows():
        if "student_id" in row:
            stu = by_id.get(row["student_id"])
        else:
            stu = by_name.get((row["Nachname"], row["Vorname"]))
        if stu is None:
            continue

        niveau = row.get("Niveau")
        link = ses.query(StudentSubject).filter_by(student_id=stu.id, subject_id=subj.id).first()
        if link is None:
            ses.add(StudentSubject(student=stu, subject=subj,
                                   niveau=niveau if isinstance(niveau, str) and niveau else None))
        elif isinstance(niveau, str):
            link.niveau = niveau or None

        cleared: set[int] = set()
        written: dict[int, str] = {}
        for col_id, raw_val in row.items():
            if col_id in ("student_id", "Nachname", "Vorname", "Niveau") or pd.isna(raw_val):
                continue
            try:
                topic_id = int(col_id)
            except (ValueError, TypeError):
                continue
            value = _clean_grade(raw_val)
            if value:
                written[topic_id] = value
            else:
                cleared.update(same_name.get(topic_name.get(topic_id), [topic_id]))

        cleared -= written.keys()
        if cleared:
            ses.query(Grade).filter(Grade.student_id == stu.id,
                                    Grade.topic_id.in_(cleared)).delete(synchronize_session=False)
        for topic_id, value in written.items():
            grade_row = ses.query(Grade).filter_by(student_id=stu.id, topic_id=topic_id).first()
            if grade_row:
                grade_row.value = value
            else:
                ses.add(Grade(student_id=stu.id, topic_id=topic_id, value=value))
        ses.commit()
