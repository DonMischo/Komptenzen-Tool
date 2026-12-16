"""Halbjahr vs. Endjahr: own topic set and the four-page layout."""
from __future__ import annotations

import datetime
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import db_helpers
import db_schema as S
import export
import report_html as R
from competence_data import COMPETENCES, HJ_BLOCK, HJ_EDITABLE, HJ_TOPICS

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("name,expected", [("reports_2025_26_hj", True), ("reports_2025_26_ej", False),
                                           (None, False)])
def test_term_comes_from_the_database_name(name, expected):
    ses = SimpleNamespace(get_bind=lambda: SimpleNamespace(url=SimpleNamespace(database=name)))
    assert S.is_halbjahr(ses) is expected


@pytest.fixture
def seeded(db_session):
    S.populate_from_dict(COMPETENCES, db_session)
    cls = S.SchoolClass(name="7x")
    db_session.add(cls)
    db_session.flush()
    return db_session


class TestTopicSwitch:
    def test_halbjahr_needs_no_selection_and_keeps_catalogue_order(self, seeded, monkeypatch):
        monkeypatch.setattr(db_helpers, "is_halbjahr", lambda ses: True)
        topics = db_helpers.get_topics_by_subject("Deutsch", seeded, class_name="7x")
        assert [t.name for t in topics] == ["Texte lesen und verstehen", "Texte schreiben",
                                            "Rechtschreib- und Grammatikregeln beherrschen"]
        assert db_helpers.get_blocks("Deutsch", seeded) == [HJ_BLOCK]
        assert "Kunst" in db_helpers.get_subjects(seeded)

    def test_endjahr_never_shows_halbjahr_rows(self, seeded):
        topics = db_helpers.get_topics_by_subject("Deutsch", seeded)
        assert topics and all(t.block != HJ_BLOCK for t in topics)
        assert HJ_BLOCK not in db_helpers.get_blocks("Deutsch", seeded)
        assert "Kunst" not in db_helpers.get_subjects(seeded)

    @pytest.mark.parametrize("endjahr", [False, True])
    def test_report_uses_the_topics_of_its_term(self, seeded, endjahr):
        sy = S.SchoolYear(name="2025/2026", endjahr=endjahr, report_day=datetime.date(2026, 2, 13))
        stu = S.Student(first_name="Kim", last_name="Muster", lb=False, gb=False,
                        birthday=datetime.date(2014, 1, 1),
                        class_id=seeded.query(S.SchoolClass).filter_by(name="7x").one().id)
        deutsch = seeded.query(S.Subject).filter_by(name="Deutsch").one()
        seeded.add_all([sy, stu])
        seeded.flush()
        seeded.add(S.StudentSubject(student_id=stu.id, subject_id=deutsch.id, niveau="2"))
        hj_topic = min((t for t in deutsch.topics if t.block == HJ_BLOCK), key=lambda t: t.id)
        seeded.add(S.Grade(student_id=stu.id, topic_id=hj_topic.id, value="1"))
        seeded.commit()

        topics = export._student_data(stu, sy, set(), seeded)["subjects"][0]["topics"]
        titles = [t["title"] for t in topics]
        assert ("Texte schreiben" in titles) is not endjahr
        if not endjahr:
            assert len(titles) == 3 and topics[0]["grade"] == 1
            assert topics[0]["competences"] == []  # the row title is the competence


def test_existing_halbjahr_database_gets_the_rows_once(db_session, sqlite_engine):
    S.populate_from_dict({"Deutsch": {"5": {"Lesen": ["Ich kann lesen."]}}}, db_session)
    S._add_halbjahr_topics(sqlite_engine)
    S._add_halbjahr_topics(sqlite_engine)
    deutsch = db_session.query(S.Subject).filter_by(name="Deutsch").one()
    db_session.refresh(deutsch)
    assert sorted(t.block for t in deutsch.topics) == ["5"] + [HJ_BLOCK] * 5  # 3 fixed, 2 spare


def _data(**overrides):
    def topic(title, grade=1):
        return {"title": title, "grade": grade, "competences": []}

    data = {"first_name": "Kim", "last_name": "Muster", "classRoom": "5a", "date_of_birth": "01.01.2014",
            "school_year": "2025/2026", "part_of_year": "Halbjahr", "report_date": "13.02.2026",
            "personal_text": "", "comment": "", "absenceDaysTotal": 0, "absenceDaysUnauthorized": 0,
            "absenceHoursTotal": 0, "absenceHoursUnauthorized": 0, "lb": False, "gb": False,
            "subjects": [
                {"name": "Deutsch", "level": 2, "topics": [topic("Texte schreiben")]},
                {"name": "Kunst", "level": "HJ2", "topics": []},
                {"name": "Werkstätten", "level": "",
                 "topics": [topic("Technisches Werken"), topic("Sport", "HJ2")]},
                {"name": "Mitarbeit und Verhalten", "level": 2,
                 "topics": [topic("respektvoller Umgang mit Anderen"), topic("Mitarbeit")]},
            ]}
    data.update(overrides)
    return data


class TestTables:
    def test_groups_labels_and_level_line(self):
        out = R._hj_tables(_data())
        headings = ["Deutsch", "Naturwissenschaften", "musisch-künstlerische", "Sozialkompetenzen",
                    "Methodenkompetenzen"]
        positions = [out.index(f'colspan="5">{h}') for h in headings]
        assert positions == sorted(positions)
        assert "überwiegend auf Anforderungsebene <span class=\"lv2\">blau</span>" in out
        assert "Werkstatt – Technisches Werken" in out and "Werkstatt – Sport" in out

    def test_three_grade_columns(self):
        def ticks(grade):
            cells = R._grade_cells(grade).split("</td>")[:-1]
            return ["M1.16 .48h.33" in cell for cell in cells]

        assert ticks(1) == ticks(2) == [True, False, False]
        assert ticks(3) == [False, True, False] and ticks(4) == [False, False, True]
        assert 'colspan="3"' in R._grade_cells("HJ2")

    def test_second_half_year_subject_keeps_its_level_cell(self):
        out = R._hj_tables(_data())
        row = out[out.index(">Kunst<"):].split("</tr>")[0]
        assert "bis Klasse 8 ohne Niveau" in row and "wird im 2. Halbjahr belegt" in row


class TestRender:
    """Needs WeasyPrint with its system libraries (present in the Docker image)."""

    def _render(self, tmp_path, **overrides):
        try:
            import weasyprint  # noqa: F401
        except (ImportError, OSError):
            pytest.skip("WeasyPrint not available")
        pypdf = pytest.importorskip("pypdf")
        pdf = tmp_path / "hj.pdf"
        warning = R.render_pdf(_data(**overrides), pdf, ROOT / "HtmlTemplate", ROOT / "TexTemplate")
        return warning, [p.extract_text() for p in pypdf.PdfReader(pdf).pages]

    def test_four_pages_back_cover_inside(self, tmp_path):
        warning, pages = self._render(tmp_path)
        assert warning is None and len(pages) == 4
        assert "Versäumnisse" in pages[0] and "Bemerkungen" not in pages[0]
        assert "Zeugnis" in pages[1] and "Deutsch" in pages[2]

    @pytest.mark.parametrize("class_name,extra", [
        ("5c", ["Technisches Werken", "Medienbildung und Informatik"]),
        ("6c", ["Französisch Schnupperkurs", "Medienbildung und Informatik"]),
        ("7c", ["Wahlpflichtbereich - Französisch", "Chemie", "Physik"]),
    ])
    def test_all_extra_rows_still_fit_on_four_pages(self, tmp_path, class_name, extra):
        """The fullest cases: every main row reworded to the editor's 70
        characters and every spare row in use."""
        long = "Wortschatzarbeit und Grammatik sicher anwenden und selbstständig prüfen"[:70]

        def subject(name):
            rows = HJ_TOPICS[name]
            if name in HJ_EDITABLE:
                rows = [long] * len(rows)
            return {"name": name, "level": 2,
                    "topics": [{"title": t, "grade": 1, "competences": []} for t in rows]}

        names = ["Deutsch", "Mathematik", "Englisch", "MNT - Projekt Lutherpark", "Geografie",
                 "Geschichte", "Evangelische Religionslehre", "Kunst", "Musik", "Sport",
                 "Werkstätten", "Mitarbeit und Verhalten"] + extra
        warning, pages = self._render(tmp_path, classRoom=class_name,
                                      subjects=[subject(n) for n in names])
        assert warning is None and len(pages) == 4

    def test_report_text_is_left_out_and_reported(self, tmp_path):
        warning, pages = self._render(tmp_path, personal_text="Geheimtext")
        assert "Zeugnistext" in warning and not any("Geheimtext" in p for p in pages)

    def test_too_much_text_is_reported(self, tmp_path):
        warning, _ = self._render(tmp_path, subjects=[
            {"name": "Deutsch", "level": "Sehr lang. " * 900, "topics": []}])
        assert "4 Seiten" in warning


def test_halbjahr_through_the_api(client, sqlite_engine, monkeypatch, tmp_path):
    """Competence list, saving the Kunst grades, overview and export of one pupil."""
    from sqlalchemy.orm import Session

    from routers import overview, students

    for module in (db_helpers, students, overview):
        monkeypatch.setattr(module, "is_halbjahr", lambda ses: True)
    with Session(sqlite_engine) as ses:
        S.populate_from_dict(COMPETENCES, ses)
        cls = S.SchoolClass(name="5h")
        ses.add(cls)
        ses.flush()
        stu = S.Student(first_name="Kim", last_name="Muster", class_id=cls.id, lb=False, gb=False,
                        birthday=datetime.date(2014, 1, 1))
        sy = S.SchoolYear(name="2025/2026", endjahr=False, report_day=datetime.date(2026, 2, 13))
        ses.add_all([stu, sy])
        ses.commit()
        stu_id = stu.id

    listed = client.get("/api/competences",
                        params={"class_name": "5h", "subject": "Kunst", "block": HJ_BLOCK}).json()
    assert "'selected': True" in str(listed) and "'selected': False" not in str(listed)

    matrix = client.get("/api/students/matrix", params={"class_name": "5h", "subject": "Kunst"}).json()
    assert [c["label"] for c in matrix["columns"]] == ["Kunst"]
    topic_id = str(matrix["columns"][0]["topic_id"])
    saved = client.post("/api/students/matrix", json={"class_name": "5h", "subject": "Kunst", "rows": [
        {**matrix["rows"][0], "niveau": "8", "grades": {topic_id: "2"}}]})
    assert saved.status_code == 200

    status = client.get("/api/overview/grades", params={"class_name": "5h"}).json()
    kunst = status["students"][0]["subjects"]["Kunst"]
    assert (kunst["grades_given"], kunst["total_grades"]) == (1, 1)

    monkeypatch.setattr(export, "_root_dir", lambda *a: tmp_path)
    with Session(sqlite_engine) as ses:
        cl_dir, bases, _ = export.prepare_export([stu_id], "5h", ses, "html")
        data = json.loads((cl_dir / f"{bases[0]}.json").read_text(encoding="utf-8"))
        assert data["part_of_year"] == "Halbjahr"
        assert data["subjects"][0]["topics"] == [{"title": "Kunst", "grade": 2, "competences": []}]
        with pytest.raises(RuntimeError, match="HTML"):
            export.prepare_export([stu_id], "5h", ses, "latex")


def test_own_rows_belong_to_one_class(client, sqlite_engine, monkeypatch, tmp_path):
    """Class 7y rewords one English row and adds one; class 7z keeps the standard rows."""
    from sqlalchemy.orm import Session

    from routers import competences, overview, students

    for module in (db_helpers, competences, students, overview):
        monkeypatch.setattr(module, "is_halbjahr", lambda ses: True)
    monkeypatch.setattr(export, "_root_dir", lambda *a: tmp_path)
    standard = ["sich mündlich äußern", "kurze Texte verstehen",
                "Wörter, Wortgruppen und kurze Texte schreiben"]
    with Session(sqlite_engine) as ses:
        S.populate_from_dict(COMPETENCES, ses)
        ids = {}
        for name in ("7y", "7z"):
            cls = S.SchoolClass(name=name)
            ses.add(cls)
            ses.flush()
            stu = S.Student(first_name="Kim", last_name=name, class_id=cls.id, lb=False, gb=False,
                            birthday=datetime.date(2013, 1, 1))
            ses.add(stu)
            ses.flush()
            ids[name] = stu.id
        ses.add(S.SchoolYear(name="2025/2026", endjahr=False, report_day=datetime.date(2026, 2, 13)))
        ses.commit()

    def topics():
        return client.get("/api/competences", params={
            "class_name": "7y", "subject": "Englisch", "block": HJ_BLOCK}).json()["topics"]

    def write(topic, text, class_name="7y"):
        return client.post("/api/competences/custom", json={
            "class_name": class_name, "topic_id": topic["topic_id"], "text": text})

    def matrix(name):
        return client.get("/api/students/matrix",
                          params={"class_name": name, "subject": "Englisch"}).json()

    def labels(name):
        return [c["label"] for c in matrix(name)["columns"]]

    def save(name, grades):
        rows = [{**matrix(name)["rows"][0], "niveau": "3", "grades": grades}]
        assert client.post("/api/students/matrix", json={
            "class_name": name, "subject": "Englisch", "rows": rows}).status_code == 200

    def printed(name):
        with Session(sqlite_engine) as ses:
            cl_dir, bases, _ = export.prepare_export([ids[name]], name, ses, "html")
            data = json.loads((cl_dir / f"{bases[0]}.json").read_text(encoding="utf-8"))
        return [(t["title"], t["grade"]) for t in data["subjects"][0]["topics"]]

    first, spare = topics()[0], next(t for t in topics() if t["topic_name"].startswith("Zusatz"))
    assert write(first, "old wording").status_code == 200
    assert write(first, "irregular verbs").status_code == 200  # replaces, does not add
    assert write(spare, "Hefterführung").status_code == 200
    assert write(spare, "  ").status_code == 400

    own = ["irregular verbs", *standard[1:], "Hefterführung"]
    assert labels("7y") == own and labels("7z") == standard
    save("7y", {str(c["topic_id"]): "2" for c in matrix("7y")["columns"]})
    save("7z", {str(c["topic_id"]): "1" for c in matrix("7z")["columns"]})
    assert printed("7y") == [(t, 2) for t in own]
    assert printed("7z") == [(t, 1) for t in standard]
    preview = client.get("/api/competences/preview",
                         params={"class_name": "7y", "subject": "Englisch"}).json()
    assert [t["title"] for t in preview["topics"]] == own

    def total(name):
        status = client.get("/api/overview/grades", params={"class_name": name}).json()
        english = status["students"][0]["subjects"]["Englisch"]
        return english["grades_given"], english["total_grades"]

    assert total("7y") == (4, 4) and total("7z") == (3, 3)

    # Removing the added row takes its grades with it; restoring a fixed row keeps them.
    spare_text = next(t for t in topics() if t["topic_id"] == spare["topic_id"])["custom_competences"][0]
    assert client.delete(f"/api/competences/custom/{spare_text['id']}").status_code == 200
    assert client.delete(f"/api/competences/custom/{topics()[0]['custom_competences'][0]['id']}").status_code == 200
    assert printed("7y") == [(t, 2) for t in standard]
    write(spare, "Vokabeln")
    assert printed("7y")[-1] == ("Vokabeln", "")

    # Übersicht does not offer the row texts as "own competences" (editing one
    # there could blank a row), and the LB profile shows the class's wording.
    write(topics()[0], "irregular verbs")
    assert client.get("/api/overview/custom-competences", params={"class_name": "7y"}).json() == []
    status = client.get("/api/overview/competences", params={"class_name": "7y"}).json()
    assert {s["custom_count"] for s in status["subjects"]} == {0}
    with Session(sqlite_engine) as ses:
        ses.get(S.Student, ids["7y"]).lb = True
        ses.commit()
    profile = client.get(f"/api/students/{ids['7y']}/lb-profile").json()
    english = next(s for s in profile["subjects"] if s["name"] == "Englisch")
    assert [t["label"] for t in english["topics"]] == ["irregular verbs", *standard[1:], "Vokabeln"]

    with Session(sqlite_engine) as ses:
        sport = ses.query(S.Topic).join(S.Subject).filter(
            S.Subject.name == "Sport", S.Topic.block == HJ_BLOCK).one().id
    assert write({"topic_id": sport}, "Turnen").status_code == 400


def test_sample_pupils_are_created_and_removed_again(client, sqlite_engine, monkeypatch, tmp_path):
    from sqlalchemy.orm import Session

    import halbjahr_test_data as T
    from routers import setup

    for module in (db_helpers, setup):
        monkeypatch.setattr(module, "is_halbjahr", lambda ses: True)
    monkeypatch.setattr(export, "_root_dir", lambda *a: tmp_path)
    with Session(sqlite_engine) as ses:
        S.populate_from_dict(COMPETENCES, ses)
        other = S.SchoolClass(name="7c")  # a real class that must stay untouched
        ses.add(other)
        ses.flush()
        ses.add(S.Student(first_name="Kim", last_name="Echt", class_id=other.id, lb=False, gb=False,
                          birthday=datetime.date(2013, 1, 1)))
        ses.add(S.SchoolYear(name="2025/2026", endjahr=False, report_day=datetime.date(2026, 2, 13)))
        ses.commit()

    for _ in range(2):  # twice: nothing is doubled
        assert client.post("/api/setup/testdata").status_code == 200

    with Session(sqlite_engine) as ses:
        assert ses.query(S.Student).count() == 4 and ses.query(S.CustomCompetence).count() == 4
        for class_name, pupil in T.PUPILS.items():
            stu = ses.query(S.Student).filter_by(last_name=pupil["last"]).one()
            # every row of every subject is filled, except Kunst in the second half-year
            given = sum(len([g for g in grades if g]) for _, grades in pupil["subjects"].values())
            assert len(stu.grades) == given
            cl_dir, bases, _ = export.prepare_export([stu.id], class_name, ses, "html")
            data = json.loads((cl_dir / f"{bases[0]}.json").read_text(encoding="utf-8"))
            assert {s["name"] for s in data["subjects"]} == set(pupil["subjects"])
            if class_name == "7t":
                english = next(s for s in data["subjects"] if s["name"] == "Englisch")
                assert [t["title"] for t in english["topics"]] == list(pupil["rows"]["Englisch"].values())

    assert client.delete("/api/setup/testdata").status_code == 200
    with Session(sqlite_engine) as ses:
        assert [c.name for c in ses.query(S.SchoolClass)] == ["7c"]
        assert [s.last_name for s in ses.query(S.Student)] == ["Echt"]
        assert ses.query(S.Grade).count() == 0 and ses.query(S.CustomCompetence).count() == 0
