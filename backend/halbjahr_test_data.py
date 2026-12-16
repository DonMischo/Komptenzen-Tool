# halbjahr_test_data.py
"""
Test data for the Halbjahreszeugnis: one pupil each in 5t, 6t and 7t, with the
levels, grades and absences of three sample reports. Names and birthdays are
invented. Safe to call multiple times.
"""
from __future__ import annotations
from datetime import date

from sqlalchemy import delete as sql_delete
from sqlalchemy.orm import Session

from competence_data import HJ_BLOCK, HJ_SPARE_ROWS
from db_helpers import add_custom_competence
from db_schema import (
    ClassCompetence, CustomCompetence, SchoolClass, Student, Subject, Topic,
)
from generate_test_data import _upsert_grade, _upsert_student, _upsert_student_subject

# Per subject: (Niveau, one grade per row in catalogue order).
# "1" = erfüllt, "3" = teilweise, "4" = nicht erfüllt; a "2" counts as erfüllt.
_COMMON = {
    "Musik": ("8", "1"),
    "Mitarbeit und Verhalten": ("", "111111"),
}

PUPILS = {
    "5t": {
        "first": "Nele", "last": "Probe", "birthday": date(2015, 11, 2), "days": 1, "lessons": 3,
        "subjects": {
            **_COMMON,
            "Deutsch": ("2", "233"),
            "Mathematik": ("2", "2222"),
            "Englisch": ("1", "323"),
            "MNT - Projekt Lutherpark": ("2", "2"),
            "Technisches Werken": ("2", "2"),
            "Medienbildung und Informatik": ("2", "2"),
            "Geografie": ("2", "2"),
            "Geschichte": ("1", "2"),
            "Evangelische Religionslehre": ("2", "1"),
            "Kunst": ("8", "1"),
            "Sport": ("", "2"),
            "Werkstätten": ("", ["1", "HJ2"]),
            "Mitarbeit und Verhalten": ("", "111212"),
        },
    },
    "6t": {
        "first": "Lina", "last": "Beispiel", "birthday": date(2014, 9, 23), "days": 4, "lessons": 28,
        "subjects": {
            **_COMMON,
            "Deutsch": ("2", "212"),
            "Mathematik": ("2", "1111"),
            "Englisch": ("2", "322"),
            "Französisch Schnupperkurs": ("8", "2"),
            "MNT - Projekt Lutherpark": ("2", "1"),
            "Medienbildung und Informatik": ("2", "1"),
            "Geografie": ("2", "2"),
            "Geschichte": ("2", "2"),
            "Evangelische Religionslehre": ("2", "1"),
            "Kunst": ("8", "1"),
            "Sport": ("", "2"),
            "Werkstätten": ("", "11"),
        },
    },
    "7t": {
        "first": "Mara", "last": "Muster", "birthday": date(2013, 5, 14), "days": 15, "lessons": 2,
        "subjects": {
            **_COMMON,
            "Deutsch": ("2", "113"),
            "Mathematik": ("2", "2233"),
            "Englisch": ("3", "2311"),
            "Wahlpflichtbereich - Französisch": ("2", "2"),
            "MNT - Projekt Lutherpark": ("2", "2"),
            "Chemie": ("3", "3"),
            "Physik": ("3", "3"),
            "Geografie": ("3", "3"),
            "Geschichte": ("3", "3"),
            "Evangelische Religionslehre": ("3", "2"),
            "Kunst": ("HJ2", ""),
            "Musik": ("8", "2"),
            "Sport": ("", "2"),
            "Werkstätten": ("", "12"),
        },
        # The class's own wording; the fourth row is an added one.
        "rows": {"Englisch": {
            "sich mündlich äußern": "irregular verbs",
            "kurze Texte verstehen": "picture description, word order",
            "Wörter, Wortgruppen und kurze Texte schreiben": "Wortschatzarbeit: 100 most common A2 words",
            HJ_SPARE_ROWS[0]: "Hefterführung",
        }},
    },
}


def _rows(ses: Session, subject_id: int) -> list[Topic]:
    return ses.query(Topic).filter_by(subject_id=subject_id, block=HJ_BLOCK).order_by(Topic.id).all()


def generate_halbjahr(ses: Session) -> str:
    """Create the three pupils. Only for a half-year database."""
    subjects = {s.name: s.id for s in ses.query(Subject).all()}
    for class_name, pupil in PUPILS.items():
        school_class = ses.query(SchoolClass).filter_by(name=class_name).first()
        if school_class is None:
            school_class = SchoolClass(name=class_name)
            ses.add(school_class)
            ses.flush()
        stu = _upsert_student(ses, pupil["last"], pupil["first"], pupil["birthday"], school_class.id)
        stu.days_absent_excused = pupil["days"]
        stu.lessons_absent_excused = pupil["lessons"]

        for name, texts in pupil.get("rows", {}).items():
            ids = {t.name: t.id for t in _rows(ses, subjects[name])}
            for row, text in texts.items():
                add_custom_competence(school_class.id, ids[row], text, ses)

        for name, (niveau, grades) in pupil["subjects"].items():
            _upsert_student_subject(ses, stu.id, subjects[name], niveau or None)
            for topic, grade in zip(_rows(ses, subjects[name]), grades):
                _upsert_grade(ses, stu.id, topic.id, grade)
    ses.commit()
    return f"✅ Halbjahres-Testdaten generiert — je ein Schüler in {', '.join(PUPILS)}."


def clear_halbjahr(ses: Session) -> str:
    """Remove the three pupils; their class goes too if nobody else is in it."""
    removed = 0
    for class_name, pupil in PUPILS.items():
        school_class = ses.query(SchoolClass).filter_by(name=class_name).first()
        if school_class is None:
            continue
        for stu in ses.query(Student).filter_by(
            class_id=school_class.id, last_name=pupil["last"],
            first_name=pupil["first"], birthday=pupil["birthday"],
        ):
            ses.delete(stu)  # takes grades and subject links with it
            removed += 1
        ses.flush()
        if not ses.query(Student).filter_by(class_id=school_class.id).count():
            for model in (ClassCompetence, CustomCompetence):
                ses.execute(sql_delete(model).where(model.class_id == school_class.id))
            ses.delete(school_class)
    ses.commit()
    return f"✅ {removed} Testschüler entfernt."
