# routers/werkstatt_import.py — take over grades from the Werkstatt-Tool's JSON export
from __future__ import annotations

from collections import defaultdict

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from competence_data import HJ_BLOCK
from db_helpers import persist_grade_matrix
from db_schema import (
    ClassCompetence, Grade, SchoolClass, SchoolYear, Student, Subject, Topic, is_halbjahr,
)
from deps import get_current_admin, get_db
from schemas import WerkstattApplyRequest, WerkstattApplyResponse, WerkstattFile

router = APIRouter(dependencies=[Depends(get_current_admin)])

# Werkstatt-Tool: 1 erfüllt, 2 teilweise, 3 nicht erfüllt. Here the grades keep
# the codes of the former four-step scale: 1, 3, 4 (see report_html._grade_cells).
GRADE_FROM_WERKSTATT = {1: "1", 2: "3", 3: "4"}
WERKSTAETTEN = "Werkstätten"
# Subjects the Halbjahreszeugnis has no Werkstatt row for, only a subject row.
OWN_ROW_SUBJECTS = ("Kunst", "Musik")


def _norm(name: str) -> str:
    return " ".join(name.replace("-", " ").split()).casefold()


def _target(db: Session, subject: str) -> tuple[Topic | None, bool]:
    """Where a Werkstatt grade of `subject` goes in this database, and whether
    that is the subject's own row instead of a Werkstätten row."""
    halbjahr = is_halbjahr(db)

    def find(subject_name: str) -> Topic | None:
        return db.scalars(
            select(Topic).join(Subject)
            .where(Subject.name == subject_name, Topic.name == subject,
                   (Topic.block == HJ_BLOCK) if halbjahr else (Topic.block != HJ_BLOCK))
            .order_by(Topic.id.desc())
        ).first()

    topic = find(WERKSTAETTEN)
    if topic is None and halbjahr and subject in OWN_ROW_SUBJECTS:
        return find(subject), True
    return topic, False


def _warnings(db: Session, data: WerkstattFile) -> list[str]:
    warnings = []
    term = "hj" if is_halbjahr(db) else "ej"
    if data.term != term:
        names = {"hj": "Halbjahr", "ej": "Endjahr"}
        warnings.append(f"Die Datei enthält Noten für das {names[data.term]}, "
                        f"die gewählte Datenbank ist für das {names[term]}.")
    years = {y.name for y in db.scalars(select(SchoolYear))}
    if years and data.school_year not in years:
        warnings.append(f"Die Datei ist aus dem Schuljahr {data.school_year}, "
                        f"die Datenbank aus {', '.join(sorted(years))}.")
    return warnings


@router.post("/preview")
def preview(data: WerkstattFile, db: Session = Depends(get_db)):
    targets = {name: _target(db, name) for stu in data.students for name in stu.subjects}

    by_class: dict[str, list[Student]] = defaultdict(list)
    class_names = {s.class_name for s in data.students}
    for stu in db.scalars(
        select(Student).join(SchoolClass).where(SchoolClass.name.in_(class_names))
        .order_by(Student.last_name, Student.first_name)
    ):
        by_class[stu.school_class.name].append(stu)

    ids = [s.id for members in by_class.values() for s in members]
    topic_ids = [t.id for t, _ in targets.values() if t is not None]
    current = {
        (g.student_id, g.topic_id): g.value
        for g in db.scalars(select(Grade).where(Grade.student_id.in_(ids), Grade.topic_id.in_(topic_ids)))
        if g.value
    }

    rows = []
    for stu in data.students:
        key = (_norm(stu.last_name), _norm(stu.first_name))
        members = by_class.get(stu.class_name, [])
        matches = [m for m in members if (_norm(m.last_name), _norm(m.first_name)) == key]
        rows.append({
            "last_name": stu.last_name,
            "first_name": stu.first_name,
            "class_name": stu.class_name,
            # two pupils of the same name in one class: the user has to choose
            "student_id": matches[0].id if len(matches) == 1 else None,
            "subjects": [
                {
                    "subject": name,
                    # a Werkstatt still without a grade may change the picture: no suggestion
                    "grade": "" if cell.missing else GRADE_FROM_WERKSTATT.get(cell.grade, ""),
                    "missing": cell.missing,
                    "entries": [e.model_dump() for e in cell.entries],
                }
                for name, cell in stu.subjects.items()
            ],
        })

    return {
        "warnings": _warnings(db, data),
        "rows": rows,
        "targets": {
            name: None if topic is None else {"label": f"{topic.subject.name} – {topic.name}"
                                              if topic.subject.name == WERKSTAETTEN else topic.subject.name,
                                              "own_row": own_row}
            for name, (topic, own_row) in targets.items()
        },
        "classes": {
            cls: [
                {
                    "student_id": m.id,
                    "name": f"{m.last_name}, {m.first_name}",
                    "gb": bool(m.gb),
                    "current": {name: current[(m.id, topic.id)]
                                for name, (topic, _) in targets.items()
                                if topic is not None and (m.id, topic.id) in current},
                }
                for m in by_class.get(cls, [])
            ]
            for cls in class_names
        },
    }


def _select_competences(db: Session, class_id: int, topic: Topic) -> bool:
    """The Zeugnis only prints selected topics. Selects the topic for a class
    that already made its selection. False if the class has none yet: adding
    one row would then hide every other topic of the class."""
    links = {cc.competence_id: cc for cc in db.scalars(
        select(ClassCompetence).where(ClassCompetence.class_id == class_id))}
    if not any(cc.selected for cc in links.values()):
        return False
    for comp in topic.competences:
        if comp.id not in links:
            db.add(ClassCompetence(class_id=class_id, competence_id=comp.id, selected=True))
        else:
            links[comp.id].selected = True
    db.commit()
    return True


@router.post("/apply", response_model=WerkstattApplyResponse)
def apply(req: WerkstattApplyRequest, db: Session = Depends(get_db)):
    students = {s.id: s for s in db.scalars(
        select(Student).where(Student.id.in_([i.student_id for i in req.items])))}
    targets = {name: _target(db, name) for name in {i.subject for i in req.items}}

    seen: set[tuple[int, str]] = set()
    for item in req.items:
        if item.student_id not in students:
            raise HTTPException(400, "Schüler nicht gefunden – bitte Datei neu laden.")
        if (item.student_id, item.subject) in seen:
            name = students[item.student_id]
            raise HTTPException(400, f"{name.first_name} {name.last_name} ist doppelt zugeordnet.")
        seen.add((item.student_id, item.subject))

    # (class, subject row of the grade table) -> student -> topic id -> grade
    writes: dict[tuple[int, str], dict[int, dict[int, str]]] = defaultdict(dict)
    topics: dict[tuple[int, int], Topic] = {}
    written = unchanged = skipped = 0
    for item in req.items:
        topic, own_row = targets[item.subject]
        if topic is None or (own_row and not req.own_rows):
            skipped += 1
            continue
        old = db.scalar(select(Grade.value).where(
            Grade.student_id == item.student_id, Grade.topic_id == topic.id))
        if old == item.grade:
            unchanged += 1
            continue
        if old and not req.overwrite:
            skipped += 1
            continue
        stu = students[item.student_id]
        writes[(stu.class_id, topic.subject.name)].setdefault(stu.id, {})[topic.id] = item.grade
        topics[(stu.class_id, topic.id)] = topic
        written += 1

    # Untouched grades of an unchanged row must still make its topic visible.
    for item in req.items:
        topic, own_row = targets[item.subject]
        if topic is not None and not (own_row and not req.own_rows):
            topics[(students[item.student_id].class_id, topic.id)] = topic

    for (class_id, subject), per_student in writes.items():
        frame = pd.DataFrame([
            {"student_id": sid, "Nachname": students[sid].last_name, "Vorname": students[sid].first_name,
             **{str(tid): value for tid, value in grades.items()}}
            for sid, grades in per_student.items()
        ], dtype=object)
        persist_grade_matrix(db.get(SchoolClass, class_id).name, subject, frame, db)

    unselected: set[str] = set()
    if not is_halbjahr(db):
        for (class_id, _), topic in topics.items():
            if not _select_competences(db, class_id, topic):
                unselected.add(db.get(SchoolClass, class_id).name)

    return WerkstattApplyResponse(written=written, unchanged=unchanged, skipped=skipped,
                                  classes_without_selection=sorted(unselected))
