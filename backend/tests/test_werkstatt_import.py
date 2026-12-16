"""Import of the Werkstatt-Tool export: scale, matching, targets, selections."""
from __future__ import annotations

import datetime

import pytest

import db_helpers
import db_schema as S
from competence_data import HJ_BLOCK
from routers import werkstatt_import as wi

API = "/api/admin/werkstatt-import"
SUBJECTS = ("Technisches Werken", "Musik", "Kunst", "Sport")


@pytest.fixture
def seeded(db_session):
    S.populate_from_dict({
        "Werkstätten": {"5/6": {t: ["Werkstatt"] for t in SUBJECTS},
                        HJ_BLOCK: {t: [t] for t in ("Technisches Werken", "Sport")}},
        "Kunst": {HJ_BLOCK: {"Kunst": ["Kunst"]}},
        "Musik": {HJ_BLOCK: {"Musik": ["Musik"]}},
        "Deutsch": {"5/6": {"Lesen": ["Ich kann lesen."]}},
    }, db_session)
    cl = S.SchoolClass(name="5a")
    db_session.add_all([cl, S.SchoolYear(name="2026/2027", endjahr=True)])
    db_session.flush()
    for first in ("Anna-Marie", "Ben"):
        db_session.add(S.Student(first_name=first, last_name="Muster", class_id=cl.id,
                                 birthday=datetime.date(2015, 1, 1), lb=False, gb=False))
    db_session.commit()
    return db_session


def _file(term="ej", **subjects):
    cells = {name.replace("_", " "): {"grade": grade, "entries": []} for name, grade in subjects.items()}
    return {"format": "werkstatt-noten", "version": 1, "school_year": "2026/2027", "term": term,
            "students": [{"last_name": "Muster", "first_name": "Anna Marie", "class_name": "5a",
                          "subjects": cells},
                         {"last_name": "Fremd", "first_name": "Kim", "class_name": "5a",
                          "subjects": cells}]}


def _pupil(ses, first="Anna-Marie"):
    return ses.query(S.Student).filter_by(first_name=first).one()


def _grades(ses, pupil):
    ses.expire_all()
    return {(g.topic.subject.name, g.topic.name): g.value
            for g in ses.query(S.Grade).filter_by(student_id=pupil.id)}


def _apply(client, ses, items, **options):
    pupil = _pupil(ses)
    r = client.post(f"{API}/apply", json={
        "items": [{"student_id": pupil.id, "subject": s, "grade": g} for s, g in items], **options})
    assert r.status_code == 200, r.text
    return r.json()


def test_preview_translates_the_scale_and_matches_names(client, seeded):
    r = client.post(f"{API}/preview", json=_file(Musik=2, Sport=3, Kunst=1, Technisches_Werken=None))
    assert r.status_code == 200, r.text
    data = r.json()
    matched, unknown = data["rows"]
    assert matched["student_id"] == _pupil(seeded).id and unknown["student_id"] is None
    assert {s["subject"]: s["grade"] for s in matched["subjects"]} == {
        "Musik": "3", "Sport": "4", "Kunst": "1", "Technisches Werken": ""}
    assert data["targets"]["Musik"] == {"label": "Werkstätten – Musik", "own_row": False}
    assert data["warnings"] == []
    assert len(data["classes"]["5a"]) == 2


def test_no_suggestion_while_a_werkstatt_is_ungraded(client, seeded):
    data = _file(Musik=2)
    data["students"][0]["subjects"]["Musik"]["missing"] = True
    row = client.post(f"{API}/preview", json=data).json()["rows"][0]
    assert row["subjects"][0]["grade"] == ""


def test_preview_warns_about_the_wrong_term(client, seeded):
    data = client.post(f"{API}/preview", json=_file(term="hj", Sport=1)).json()
    assert "Halbjahr" in data["warnings"][0]


def test_rejects_other_files(client, seeded):
    assert client.post(f"{API}/preview", json={**_file(Sport=1), "format": "x"}).status_code == 422


def test_apply_writes_grades_and_subject_link(client, seeded):
    result = _apply(client, seeded, [("Musik", "3"), ("Sport", "1")])
    assert (result["written"], result["skipped"]) == (2, 0)
    pupil = _pupil(seeded)
    assert _grades(seeded, pupil) == {("Werkstätten", "Musik"): "3", ("Werkstätten", "Sport"): "1"}
    # the Zeugnis iterates over these links
    assert [link.subject.name for link in pupil.subjects] == ["Werkstätten"]


def test_existing_grades_stay_unless_overwrite(client, seeded):
    _apply(client, seeded, [("Musik", "3")])
    assert _apply(client, seeded, [("Musik", "1")])["skipped"] == 1
    assert _grades(seeded, _pupil(seeded))[("Werkstätten", "Musik")] == "3"
    assert _apply(client, seeded, [("Musik", "1")], overwrite=True)["written"] == 1
    assert _grades(seeded, _pupil(seeded))[("Werkstätten", "Musik")] == "1"


def test_class_without_selection_is_reported_not_changed(client, seeded):
    assert _apply(client, seeded, [("Musik", "1")])["classes_without_selection"] == ["5a"]
    assert seeded.query(S.ClassCompetence).count() == 0


def test_werkstatt_row_is_selected_for_a_class_with_selections(client, seeded):
    deutsch = seeded.query(S.Competence).filter_by(text="Ich kann lesen.").one()
    cl = seeded.query(S.SchoolClass).filter_by(name="5a").one()
    seeded.add(S.ClassCompetence(class_id=cl.id, competence_id=deutsch.id, selected=True))
    seeded.commit()
    assert _apply(client, seeded, [("Musik", "1")])["classes_without_selection"] == []
    seeded.expire_all()
    assert seeded.query(S.ClassCompetence).filter_by(selected=True).count() == 2


def test_same_pupil_twice_is_refused(client, seeded):
    pupil = _pupil(seeded)
    item = {"student_id": pupil.id, "subject": "Musik", "grade": "1"}
    assert client.post(f"{API}/apply", json={"items": [item, item]}).status_code == 400


@pytest.fixture
def halbjahr(monkeypatch):
    for module in (wi, db_helpers):
        monkeypatch.setattr(module, "is_halbjahr", lambda ses: True)


def test_halbjahr_art_and_music_only_on_request(client, seeded, halbjahr):
    assert _apply(client, seeded, [("Musik", "3"), ("Sport", "1")])["skipped"] == 1
    assert _grades(seeded, _pupil(seeded)) == {("Werkstätten", "Sport"): "1"}
    _apply(client, seeded, [("Musik", "3")], own_rows=True)
    assert _grades(seeded, _pupil(seeded))[("Musik", "Musik")] == "3"
