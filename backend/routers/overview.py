# routers/overview.py — admin overview: competence status, grade status, custom competences
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from db_schema import (
    SchoolClass, Subject, Topic, Competence, ClassCompetence,
    CustomCompetence, Student, StudentSubject, Grade, is_halbjahr,
)
from competence_data import HJ_BLOCK, hj_subjects
from db_helpers import get_topics_by_subject, hj_rows, term_topics
from deps import get_db, get_current_admin, get_current_user
from schemas import (
    CompetenceStatusItem, CompetenceStatusResponse,
    SubjectGradeStatus, StudentGradeStatus, GradeStatusResponse,
    CustomCompetenceGroup, CustomCompetenceItem, CustomCompetenceUpdateRequest,
)

router = APIRouter(dependencies=[Depends(get_current_admin)])
# Teachers edit their own competences from the Kompetenzen page.
shared_router = APIRouter(dependencies=[Depends(get_current_user)])

# ---------------------------------------------------------------------------
# Subject constants
# ---------------------------------------------------------------------------

_RELEVANT: dict[str, list[str]] = {
    "5": [
        "Deutsch", "Mathematik", "Englisch", "Evangelische Religionslehre",
        "MNT - Projekt Lutherpark", "Geschichte", "Geografie",
        "Werkstätten", "Technisches Werken", "Sport", "Medienbildung und Informatik",
    ],
    "6": [
        "Deutsch", "Mathematik", "Englisch", "Evangelische Religionslehre",
        "MNT - Projekt Lutherpark", "Geschichte", "Geografie",
        "Werkstätten", "Technisches Werken", "Sport", "Medienbildung und Informatik",
    ],
    "7": [
        "Deutsch", "Mathematik", "Englisch", "Evangelische Religionslehre",
        "MNT - Projekt Lutherpark", "Physik", "Chemie",
        "Geschichte", "Geografie", "Werkstätten", "Technisches Werken", "Sport",
    ],
}

_WAHLPFLICHT = [
    "Wahlpflichtbereich - Französisch",
    "Wahlpflichtbereich - Spanisch",
    "Wahlpflichtbereich - Darstellen und Gestalten",
    "Wahlpflichtbereich - Natur und Technik",
]

_WP_NO_NIVEAU = ["Wahlpflichtbereich - Darstellen und Gestalten"]

# Regular subjects that only need a grade, not a niveau
_NO_NIVEAU_REGULAR = {"Sport", "Werkstätten"}


def _grade_level(class_name: str) -> str:
    for ch in class_name:
        if ch.isdigit():
            return ch
    return ""


def _relevant_subjects(class_name: str, halbjahr: bool = False) -> tuple[list[str], list[str]]:
    level = _grade_level(class_name)
    relevant = _RELEVANT.get(level, _RELEVANT.get("5", []))
    if halbjahr:
        relevant = relevant + hj_subjects(level)
    wahlpflicht = _WAHLPFLICHT if level == "7" else []
    return relevant, wahlpflicht


# ---------------------------------------------------------------------------
# Tab 1: Competence status
# ---------------------------------------------------------------------------

@router.get("/competences", response_model=CompetenceStatusResponse)
def get_competence_status(class_name: str, db: Session = Depends(get_db)):
    class_row = db.scalar(select(SchoolClass).where(SchoolClass.name == class_name))
    halbjahr = is_halbjahr(db)
    relevant, _ = _relevant_subjects(class_name, halbjahr)

    items: list[CompetenceStatusItem] = []
    for subj_name in relevant:
        sid = db.scalar(select(Subject.id).where(Subject.name == subj_name))
        selected_count = 0
        total_count = 0
        custom_count = 0
        if sid:
            total_count = db.execute(
                select(func.count(Competence.id))
                .join(Topic, Competence.topic_id == Topic.id)
                .where(Topic.subject_id == sid, term_topics(db))
            ).scalar() or 0
            if class_row:
                selected_count = db.execute(
                    select(func.count(ClassCompetence.competence_id))
                    .join(Competence, ClassCompetence.competence_id == Competence.id)
                    .join(Topic, Competence.topic_id == Topic.id)
                    .where(
                        ClassCompetence.class_id == class_row.id,
                        ClassCompetence.selected.is_(True),
                        Topic.subject_id == sid,
                        term_topics(db),
                    )
                ).scalar() or 0
                if halbjahr:  # fixed rows, all always selected
                    total_count = selected_count = len(hj_rows(subj_name, db, class_name))
                custom_count = db.execute(
                    select(func.count(CustomCompetence.id))
                    .join(Topic, CustomCompetence.topic_id == Topic.id)
                    .where(
                        CustomCompetence.class_id == class_row.id,
                        Topic.subject_id == sid,
                        Topic.block != HJ_BLOCK,  # there the text is the row itself
                    )
                ).scalar() or 0
        items.append(CompetenceStatusItem(
            name=subj_name,
            selected_count=selected_count,
            custom_count=custom_count,
            total_count=total_count,
        ))

    return CompetenceStatusResponse(subjects=items)


# ---------------------------------------------------------------------------
# Tab 2: Grade / niveau status
# ---------------------------------------------------------------------------

@router.get("/grades", response_model=GradeStatusResponse)
def get_grade_status(class_name: str, db: Session = Depends(get_db)):
    class_row = db.scalar(select(SchoolClass).where(SchoolClass.name == class_name))
    if not class_row:
        return GradeStatusResponse(
            students=[], relevant_subjects=[], wahlpflicht_subjects=[],
            wp_no_niveau=_WP_NO_NIVEAU, no_niveau_subjects=list(_NO_NIVEAU_REGULAR),
        )

    halbjahr = is_halbjahr(db)
    relevant, wahlpflicht = _relevant_subjects(class_name, halbjahr)
    all_subject_names = relevant + wahlpflicht

    # Build subject name → id map (skip subjects not in DB)
    subj_id_map: dict[str, int] = {}
    for name in all_subject_names:
        sid = db.scalar(select(Subject.id).where(Subject.name == name))
        if sid is not None:
            subj_id_map[name] = sid

    students = list(db.scalars(
        select(Student)
        .where(Student.class_id == class_row.id)
        .order_by(Student.last_name, Student.first_name)
    ))
    if not students:
        return GradeStatusResponse(
            students=[], relevant_subjects=relevant,
            wahlpflicht_subjects=wahlpflicht, wp_no_niveau=_WP_NO_NIVEAU,
            no_niveau_subjects=list(_NO_NIVEAU_REGULAR),
        )

    all_student_ids = [s.id for s in students]
    all_subject_ids = list(subj_id_map.values())

    # Batch: niveau per (student_id, subject_id)
    niveau_map: dict[tuple[int, int], str] = {}
    for ss in db.scalars(
        select(StudentSubject).where(
            StudentSubject.student_id.in_(all_student_ids),
            StudentSubject.subject_id.in_(all_subject_ids),
        )
    ):
        niveau_map[(ss.student_id, ss.subject_id)] = ss.niveau or ""

    # Active topics per subject (topics with ≥1 selected competence for this class)
    active_topic_count: dict[int, int] = {}  # subject_id → count
    active_topic_ids: list[int] = []
    topic_to_subject: dict[int, int] = {}
    name_of = {sid: name for name, sid in subj_id_map.items()}
    for sid in all_subject_ids:
        tids = [t.id for t in get_topics_by_subject(name_of[sid], db, class_name)
                ] if halbjahr else list(db.scalars(
            select(Topic.id)
            .join(Competence, Topic.id == Competence.topic_id)
            .join(ClassCompetence,
                  (ClassCompetence.class_id == class_row.id) &
                  (ClassCompetence.competence_id == Competence.id) &
                  ClassCompetence.selected.is_(True))
            .where(Topic.subject_id == sid, term_topics(db))
            .distinct()
        ))
        active_topic_count[sid] = len(tids)
        for tid in tids:
            active_topic_ids.append(tid)
            topic_to_subject[tid] = sid

    # Batch: count non-empty grades per (student_id, subject_id)
    grade_count_map: dict[tuple[int, int], int] = {}
    if active_topic_ids:
        for row in db.execute(
            select(Grade.student_id, Topic.subject_id, func.count(Grade.id).label("cnt"))
            .join(Topic, Grade.topic_id == Topic.id)
            .where(
                Grade.student_id.in_(all_student_ids),
                Grade.topic_id.in_(active_topic_ids),
                Grade.value.isnot(None),
                Grade.value != "",
                Grade.value != " ",
            )
            .group_by(Grade.student_id, Topic.subject_id)
        ):
            grade_count_map[(row.student_id, row.subject_id)] = row.cnt

    _STANDARD_GRADES = {"1", "2", "3", "4", "nb", "ne", ""}

    def _make_status(stu_id: int, sid: int | None, lb: bool = False) -> SubjectGradeStatus:
        if sid is None:
            return SubjectGradeStatus(has_niveau=False, grades_given=0, total_grades=0)
        niveau = niveau_map.get((stu_id, sid), "")
        # LB text mode: niveau is a long free text (not "LB", "1", "2", "3", etc.)
        is_text_mode = lb and len(niveau.strip()) > 5
        return SubjectGradeStatus(
            has_niveau=bool(niveau.strip()),
            grades_given=grade_count_map.get((stu_id, sid), 0),
            total_grades=active_topic_count.get(sid, 0),
            is_text_mode=is_text_mode,
        )

    result: list[StudentGradeStatus] = []
    for stu in students:
        subj_status: dict[str, SubjectGradeStatus] = {
            name: _make_status(stu.id, subj_id_map.get(name), lb=bool(stu.lb)) for name in relevant
        }
        wp_status: dict[str, SubjectGradeStatus] = {
            name: _make_status(stu.id, subj_id_map.get(name), lb=bool(stu.lb)) for name in wahlpflicht
        }

        result.append(StudentGradeStatus(
            student_id=stu.id,
            last_name=stu.last_name,
            first_name=stu.first_name,
            lb=bool(stu.lb),
            gb=bool(stu.gb),
            has_report_text=bool(stu.report_text and stu.report_text.strip()),
            subjects=subj_status,
            wahlpflicht=wp_status,
        ))

    return GradeStatusResponse(
        students=result,
        relevant_subjects=relevant,
        wahlpflicht_subjects=wahlpflicht,
        wp_no_niveau=_WP_NO_NIVEAU,
        no_niveau_subjects=list(_NO_NIVEAU_REGULAR),
    )


# ---------------------------------------------------------------------------
# Tab 3: Custom competences (list + edit + delete)
# ---------------------------------------------------------------------------

@router.get("/custom-competences", response_model=list[CustomCompetenceGroup])
def get_custom_competences(class_name: str, db: Session = Depends(get_db)):
    class_row = db.scalar(select(SchoolClass).where(SchoolClass.name == class_name))
    # Halbjahr texts are the report's rows, edited on the Kompetenzen page.
    if not class_row or is_halbjahr(db):
        return []

    relevant, _ = _relevant_subjects(class_name, halbjahr=False)

    groups: list[CustomCompetenceGroup] = []
    for subj_name in relevant:
        subj = db.scalar(select(Subject).where(Subject.name == subj_name))
        if not subj:
            continue
        for topic in db.scalars(
            select(Topic).where(Topic.subject_id == subj.id, term_topics(db))
            .order_by(Topic.block, Topic.name)
        ):
            customs = list(db.scalars(
                select(CustomCompetence)
                .where(
                    CustomCompetence.class_id == class_row.id,
                    CustomCompetence.topic_id == topic.id,
                )
                .order_by(CustomCompetence.id)
            ))
            if customs:
                groups.append(CustomCompetenceGroup(
                    subject=subj_name,
                    topic_id=topic.id,
                    topic_name=topic.name,
                    customs=[CustomCompetenceItem(id=cc.id, text=cc.text) for cc in customs],
                ))

    return groups


@shared_router.put("/custom-competences/{comp_id}", response_model=CustomCompetenceItem)
def update_custom_competence(
    comp_id: int,
    body: CustomCompetenceUpdateRequest,
    db: Session = Depends(get_db),
):
    cc = db.get(CustomCompetence, comp_id)
    if not cc:
        raise HTTPException(404, "Eigene Kompetenz nicht gefunden")
    cc.text = body.text.strip()
    db.commit()
    return CustomCompetenceItem(id=cc.id, text=cc.text)
