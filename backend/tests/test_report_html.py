"""Tests for the HTML/PDF Zeugnis engine."""
from __future__ import annotations

from pathlib import Path

import pytest

import report_html as R

ROOT = Path(__file__).resolve().parents[2]


class TestRichText:
    def test_user_markup_cannot_load_resources_or_run_script(self):
        out = R.rich_text('<p onclick="x()" style="background:url(file:///etc/passwd)">a'
                          '<img src="file:///etc/passwd"><link href="http://evil"><script>b</script></p>')
        for bad in ("onclick", "url(", "<img", "<link", "<script", "evil", "passwd"):
            assert bad not in out

    def test_text_is_escaped(self):
        assert R.rich_text("Tom & <b>") == "<p>Tom &amp; &lt;b&gt;</p>"

    def test_alignment_is_the_only_attribute_kept(self):
        assert R.rich_text('<p style="text-align: center; color:red">x</p>') == \
            '<p style="text-align:center">x</p>'

    def test_spaces_between_formatted_words_survive(self):
        assert "</strong> <em>" in R.rich_text("<p><strong>a</strong> <em>b</em></p>")

    def test_empty_paragraphs_become_one_gap(self):
        assert R.rich_text("<p>a</p><p></p><p></p><p>b</p>") == \
            '<p>a</p><div class="gap"></div><p>b</p>'

    def test_unclosed_tags_are_closed(self):
        assert R.rich_text("<p><strong>a") == "<p><strong>a</strong></p>"


class TestSubjectTable:
    def _table(self, level, grade=2):
        return R._subject_table({"name": "Deutsch", "level": level, "topics": [
            {"title": "Lesen", "grade": grade, "competences": [{"description": "50 % & <x>"}]}]})

    def test_grade_ticks_exactly_one_box(self):
        out = self._table(1)
        assert out.count("<svg") == 4 and out.count("M1.16 .48h.33") == 1
        assert "50 % &amp; &lt;x&gt;" in out

    @pytest.mark.parametrize("grade,text", [("ne", "nicht erteilt"), ("", "")])
    def test_non_numeric_grade_spans_all_columns(self, grade, text):
        assert f'<td colspan="4">{text}</td>' in self._table(1, grade)

    def test_free_text_level_replaces_the_competences(self):
        out = self._table("Du hast gut gearbeitet.")
        assert "Lesen" not in out and "Du hast gut gearbeitet." in out

    def test_level_line(self):
        assert "Anforderungsebene 3" in self._table(3)
        assert "bis Klasse 8 ohne" in self._table(8)


def _student(**overrides):
    data = {"first_name": "Kim", "last_name": "Muster", "classRoom": "5a", "date_of_birth": "01.01.2014",
            "school_year": "2025/2026", "part_of_year": "Endjahr", "report_date": "03.07.2026",
            "personal_text": "Hallo.", "comment": "", "absenceDaysTotal": 0, "absenceDaysUnauthorized": 0,
            "absenceHoursTotal": 0, "absenceHoursUnauthorized": 0, "lb": False, "gb": False,
            "subjects": [{"name": "Deutsch", "level": 1, "topics": []}]}
    data.update(overrides)
    return data


class TestPlainText:
    def test_newline_breaks_and_blank_line_starts_spaced_paragraph(self):
        assert R.rich_text("a\nb\n\nc") == '<p>a<br>b</p><p class="ms">c</p>'


class TestSentenceSpace:
    """TeX widens the space after a sentence; the HTML engine copies that."""

    SPACE = '<span class="ss"> </span>'

    @pytest.mark.parametrize("text", ["gut. Dann", "gut! Dann", "gut? Dann", "so: viel",
                                      "<strong>gut.</strong> Dann", "(gut.) Dann"])
    def test_after_sentence_punctuation(self, text):
        assert self.SPACE in R._sentence_space(text)

    @pytest.mark.parametrize("text", ["gut, dann", "Herr A. Meier", "am 03.07.2026 ist",
                                      '<p style="text-align:center">a b</p>'])
    def test_not_elsewhere(self, text):
        assert self.SPACE not in R._sentence_space(text)

    def test_tags_are_left_alone(self):
        tag = '<div style="margin-top: 6pt">a</div>'
        assert R._sentence_space(tag) == tag

    def test_list_numbers_keep_their_space(self):
        assert self.SPACE not in R._sentence_space(R.rich_text("<ol><li><p>a</p></li></ol>"))


class TestRender:
    """Needs WeasyPrint with its system libraries (present in the Docker image)."""

    def test_long_remarks_are_kept_and_reported(self, tmp_path):
        try:
            import weasyprint  # noqa: F401
        except (ImportError, OSError):
            pytest.skip("WeasyPrint not available")
        args = (ROOT / "HtmlTemplate", ROOT / "TexTemplate")
        assert R.render_pdf(_student(), tmp_path / "a.pdf", *args) is None
        warning = R.render_pdf(_student(comment="Zeile\n" * 30), tmp_path / "b.pdf", *args)
        assert "Bemerkungen zu lang" in warning

    @pytest.mark.parametrize("personal_text,pages", [("Hallo.", 12), ("Lang.\n\n" * 400, 15)])
    def test_page_padding(self, tmp_path, personal_text, pages):
        try:
            import weasyprint  # noqa: F401
        except (ImportError, OSError):
            pytest.skip("WeasyPrint not available")
        pypdf = pytest.importorskip("pypdf")
        pdf = tmp_path / "z.pdf"
        R.render_pdf(_student(personal_text=personal_text), pdf,
                     ROOT / "HtmlTemplate", ROOT / "TexTemplate")
        assert len(pypdf.PdfReader(pdf).pages) == pages
