"""report_html.py — Zeugnis as HTML → PDF (WeasyPrint).

Replaces the LuaLaTeX build; export.py still offers LaTeX as alternative.
Layout lives in HtmlTemplate/ (zeugnis.css, title.html, back.html), the images
are shared with TexTemplate/.

The Halbjahr report is a different, short layout (halbjahr.css on top of
zeugnis.css): exactly four A4 pages in the order back, cover, inside left,
inside right, so two pages per side on A3 give the folded sheet.

Input is the neutral student dict from export._student_data().
"""
from __future__ import annotations

import re
import textwrap
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from string import Template
from typing import Any, Dict, List

# Same padding thresholds as \newOptionalNewPage{3} / {11} in Zeugnis.tex:
# the tables start after page 3 at the earliest, the back page after page 11.
_PAD_FRONT = 3
_PAD_BACK = 11

_SPECIAL_NIVEAU = {"ne": "nicht erteilt", "HJ2": "wird im 2. Halbjahr belegt"}

# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------

# Characters Word / copy-paste leaves behind.
_STRIP_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\u00ad\u200b-\u200f\u2028\u2029\ufeff\ufffd]")


def _esc(value: Any) -> str:
    return escape(_STRIP_RE.sub("", str(value)))


def _tex_punct(value: str) -> str:
    """The typography TeX applies to ' " -- --- so both engines print alike."""
    for old, new in (("---", "—"), ("--", "–"), ("``", "“"), ("''", "”"),
                     ('"', "”"), ("'", "’"), ("`", "‘")):
        value = value.replace(old, new)
    return _esc(value)


# TeX puts extra space after the end of a sentence (not after a capital: "A. B").
_SENTENCE_END = re.compile(
    r"(?<![A-ZÄÖÜ])"
    r"([.?!:](?:[”“’)\]]|&quot;|&#x27;|</(?:strong|em|u|s|code|sup|sub|span)>)*)"
    r"[ \t\r\n]+"
    r"(?![^<>]*>)")  # never inside a tag, e.g. style="margin-top: 6pt"


def _sentence_space(html: str) -> str:
    return _SENTENCE_END.sub(r'\1<span class="ss"> </span>', html)


def _plain_paragraphs(text: str) -> str:
    """Legacy plain text: blank line = paragraph with space, newline = break."""
    text = textwrap.dedent(text.replace("\r\n", "\n").replace("\r", "\n")).strip()
    out = []
    for i, block in enumerate(re.split(r"\n{2,}", text)):
        cls = ' class="ms"' if i else ""
        out.append(f"<p{cls}>{'<br>'.join(_esc(line) for line in block.split(chr(10)))}</p>")
    return "".join(out)


# ---------------------------------------------------------------------------
# Rich text (TipTap) sanitiser — allowlist only
# ---------------------------------------------------------------------------

_KEEP = {"strong", "em", "u", "s", "code", "sup", "sub", "h1", "h2", "h3", "h4",
         "ul", "ol", "li", "table", "thead", "tbody", "tr", "td", "th", "p"}
_ALIAS = {"b": "strong", "i": "em", "strike": "s", "del": "s"}


class _Sanitizer(HTMLParser):
    """Rebuild the markup from scratch: unknown tags and all attributes are
    dropped (except p alignment), all text is escaped."""

    def __init__(self) -> None:
        super().__init__()
        self.out: List[str] = []
        self.stack: List[str] = []
        self.ol: List[int] = []

    def handle_starttag(self, tag, attrs):
        tag = _ALIAS.get(tag, tag)
        if tag == "br":
            self.out.append("<br>")
        if tag not in _KEEP:
            return
        extra = ""
        if tag == "p":
            m = re.search(r"text-align:\s*(center|right)", dict(attrs).get("style") or "")
            if m:
                extra = f' style="text-align:{m.group(1)}"'
        elif tag == "table":
            extra = ' class="richtable"'
        elif tag == "ol":
            self.ol.append(0)
        self.out.append(f"<{tag}{extra}>")
        self.stack.append(tag)
        if tag == "li":
            if "ol" in self.stack and self.ol:
                self.ol[-1] += 1
                self.out.append(f"{self.ol[-1]}. ")
            else:
                self.out.append("• ")

    def handle_endtag(self, tag):
        tag = _ALIAS.get(tag, tag)
        if tag not in self.stack:
            return
        while self.stack:
            top = self.stack.pop()
            if top == "ol" and self.ol:
                self.ol.pop()
            self.out.append(f"</{top}>")
            if top == tag:
                break

    def handle_data(self, data):
        self.out.append(_esc(data))

    def result(self) -> str:
        self.close()
        while self.stack:
            self.out.append(f"</{self.stack.pop()}>")
        html = "".join(self.out)
        # Empty paragraphs are the editor's way of adding space; several in a
        # row collapse into one gap (as in the LaTeX converter).
        return re.sub(r"(?:<p[^>]*>(?:\s|<br>)*</p>\s*)+", '<div class="gap"></div>', html)


def rich_text(value: str) -> str:
    """TipTap HTML or legacy plain text → safe HTML."""
    if not value or not value.strip():
        return ""
    if not value.strip().startswith("<"):
        return _plain_paragraphs(value)
    parser = _Sanitizer()
    parser.feed(value)
    return parser.result()


# ---------------------------------------------------------------------------
# Competence tables
# ---------------------------------------------------------------------------

def _box(checked: bool) -> str:
    # Geometry of the MSAM10 \Box / \boxtimes glyphs at 12pt, drawn as filled
    # shapes like the glyphs: PDF viewers thicken thin stroked lines.
    cross = ('<path d="M1.16 .48h.33L8.18 7.37v.35h-.33L1.16 .83Z"/>'
             '<path d="M8.18 .48v.35L1.49 7.72h-.33v-.35L7.85 .48Z"/>') if checked else ""
    return ('<svg class="box" viewBox="0 0 9.34 8.2">'
            '<path fill-rule="evenodd" d="M.68 0H8.66V8.2H.68ZM1.16 .48V7.72H8.18V.48Z"/>'
            f'{cross}</svg>')


def _grade_cells(grade: Any) -> str:
    """Three columns: erfüllt (stored 1, and 2 from the former four-step
    scale), teilweise (3) and nicht erfüllt (4)."""
    if type(grade) is int and 1 <= grade <= 4:
        return "".join(f"<td>{_box(grade in col)}</td>" for col in ((1, 2), (3,), (4,)))
    return f'<td colspan="3">{_esc(_SPECIAL_NIVEAU.get(grade, ""))}</td>'


def _level_row(level: Any) -> str:
    if level in (1, 2, 3):
        return (f'<tr><td colspan="4">Du hast vorwiegend auf <span class="lv{level}">'
                f'Anforderungsebene {level}</span> gearbeitet.</td></tr>')
    if level in (7, 8, 9):
        return f'<tr><td colspan="4">bis Klasse {level} ohne Anforderungsebene</td></tr>'
    return ""


def _simple_table(name: str, body: str) -> str:
    return (f'<table class="zt simple"><thead><tr><th class="l name">{_tex_punct(name)}</th></tr></thead>'
            f'<tbody><tr><td class="l free">{body}</td></tr></tbody></table>')


_GRADE_HEAD = ("<th><div>erfüllt</div></th>"
               "<th><div>teilweise<br>erfüllt</div></th><th><div>nicht<br>erfüllt</div></th>")


def _subject_table(subject: Dict[str, Any]) -> str:
    level = subject["level"]
    if isinstance(level, str) and level:
        if level in _SPECIAL_NIVEAU:
            body = _esc(_SPECIAL_NIVEAU[level])
        else:
            body = rich_text(level)
        return _simple_table(subject["name"], body)

    rows = []
    for topic in subject["topics"]:
        comps = "".join(f'<div class="cp">{_tex_punct(c["description"])}</div>'
                        for c in topic["competences"])
        rows.append(f'<tr><td class="l"><div class="tt">{_tex_punct(topic["title"])}</div>{comps}</td>'
                    f'{_grade_cells(topic["grade"])}</tr>')
    rows.append(_level_row(level))
    return ('<table class="zt"><colgroup><col class="c1"><col><col><col></colgroup>'
            f'<thead><tr><th class="l name">{_tex_punct(subject["name"])}</th>{_GRADE_HEAD}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')


# ---------------------------------------------------------------------------
# Halbjahr: one six-column table per group
# ---------------------------------------------------------------------------

_HJ_MAIN = ("Deutsch", "Mathematik", "Englisch")
_HJ_LEVEL = {1: "grün", 2: "blau", 3: "rot"}
_HJ_UNTIL_8 = ("Kunst", "Musik", "Französisch Schnupperkurs")
_HJ_NO_LEVEL = ("Sport", "Werkstätten", "Mitarbeit und Verhalten")
_HJ_SOCIAL = ("respektvoller Umgang mit Anderen", "regelkonformes Verhalten", "Reflexionsfähigkeit")
_WP = "Wahlpflichtbereich - "

# Group heading → (subject, topic title or None for any, printed label or None)
_HJ_GROUPS = (
    ("Wahlpflichtbereich", tuple((_WP + n, None, n) for n in
                                 ("Französisch", "Spanisch", "Darstellen und Gestalten", "Natur und Technik"))),
    ("2. Fremdsprache", (("Französisch Schnupperkurs", None, None),)),
    ("Naturwissenschaften", (
        ("MNT - Projekt Lutherpark", None, "Projekt Lutherpark (MNT, Technisches Werken)"),
        ("Technisches Werken", None, None),
        ("Werkstätten", "Technisches Werken", "Werkstatt – Technisches Werken"),
        ("Medienbildung und Informatik", None, None),
        ("Chemie", None, None), ("Physik", None, None), ("Biologie", None, None))),
    ("gesellschaftswissenschaftliche Fächer", (
        ("Geografie", None, "Geographie"), ("Geschichte", None, None),
        ("Evangelische Religionslehre", None, "Religion"))),
    ("musisch-künstlerische/sportwissenschaftliche Fächer", (
        ("Kunst", None, None), ("Musik", None, None), ("Sport", None, None),
        ("Werkstätten", "Sport", "Werkstatt – Sport"))),
    ("Sozialkompetenzen", tuple(("Mitarbeit und Verhalten", t, None) for t in _HJ_SOCIAL)),
    ("Methodenkompetenzen und Arbeitsverhalten", (("Mitarbeit und Verhalten", None, None),)),
)


def _hj_level(name: str, level: Any) -> str:
    """Content of the Anforderungsebene cell of a one-line subject."""
    if name in _HJ_UNTIL_8 and level not in (1, 2, 3):
        level = level if level in (7, 8, 9) else 8
    if level in (7, 8, 9):
        return "" if name in _HJ_NO_LEVEL else f'<span class="small">bis Klasse {level} ohne Niveau</span>'
    if name in _HJ_NO_LEVEL or level not in _HJ_LEVEL:
        return ""
    return f'<span class="lv{level}">{_HJ_LEVEL[level]}</span>'


def _hj_row(label: str, level_cell: str, grade: Any) -> str:
    return f'<tr><td class="l">{label}</td><td>{level_cell}</td>{_grade_cells(grade)}</tr>'


def _hj_text_row(label: str, level: Any) -> str:
    """A subject without topic rows: LB/GB text, "nicht erteilt" or "2. Halbjahr"."""
    if not isinstance(level, str) or not level:
        return ""
    body = _esc(_SPECIAL_NIVEAU[level]) if level in _SPECIAL_NIVEAU else rich_text(level)
    head = f"<b>{label}</b>" if label else ""
    return f'<tr><td class="l free" colspan="5">{head}{body}</td></tr>'


def _hj_table(title: str, rows: str, main: bool = False, tail: str = "") -> str:
    """`tail` is kept together when the table continues on the next page."""
    return (f'<table class="hj{" main" if main else ""}">'
            '<colgroup><col class="c1"><col class="ae"><col class="g"><col class="g"><col class="g"></colgroup>'
            f'<thead><tr><th colspan="5">{_esc(title)}</th></tr></thead><tbody>{rows}</tbody>'
            + (f'<tbody class="end">{tail}</tbody>' if tail else "") + '</table>')


def _hj_tables(data: Dict[str, Any]) -> str:
    subjects = {s["name"]: s for s in data["subjects"]}
    year5 = data["classRoom"].startswith("5")
    out, used = [], set()

    for name in _HJ_MAIN:
        subj = subjects.get(name)
        if not subj:
            continue
        used.add(name)
        level = subj["level"]
        rows = [_hj_row(_tex_punct(t["title"]), "", t["grade"]) for t in subj["topics"]]
        tail = ""
        if rows and level in _HJ_LEVEL:
            tail = (rows.pop() + f'<tr class="sum"><td colspan="5">Du hast überwiegend auf Anforderungsebene '
                    f'<span class="lv{level}">{_HJ_LEVEL[level]}</span> gearbeitet.</td></tr>')
        out.append(_hj_table(name, "".join(rows) or (not tail and _hj_text_row("", level)) or "",
                             main=True, tail=tail))

    done = set()  # (subject, topic title) already printed
    for heading, entries in _HJ_GROUPS:
        rows = ""
        for name, only, label in entries:
            subj = subjects.get(name)
            if not subj:
                continue
            used.add(name)
            if year5 and name == "MNT - Projekt Lutherpark":
                label = "Mensch-Natur-Technik"
            level = subj["level"]
            if not subj["topics"]:
                if (name, "") not in done:
                    done.add((name, ""))
                    if level in _SPECIAL_NIVEAU:  # "2. Halbjahr" in the grade columns
                        rows += _hj_row(_esc(label or name), _hj_level(name, level), level)
                    else:
                        rows += _hj_text_row(_esc(label or name), level)
                continue
            for topic in subj["topics"]:
                title = topic["title"]
                if (only and title != only) or (name, title) in done:
                    continue
                done.add((name, title))
                grade = topic["grade"]
                if grade == "" and level in _SPECIAL_NIVEAU:
                    grade = level
                # subjects with a single row are named after the subject
                text = label or (title if name == "Mitarbeit und Verhalten" else name)
                rows += _hj_row(_tex_punct(text), _hj_level(name, level), grade)
        if rows:
            out.append(_hj_table(heading, rows))

    for name, subj in subjects.items():  # e.g. Lebenspraxis
        if name not in used:
            rows = _hj_text_row("", subj["level"])
            if rows:
                out.append(_hj_table(name, rows))
    return "".join(out)


_HJ_COLUMNS = ('<div class="colhead"><table><colgroup><col class="c1"><col class="ae">'
               '<col class="g"><col class="g"><col class="g"></colgroup><tr>'
               '<td class="l">Lernziele / Kompetenzen des Fachbereiches</td>'
               + "".join(f'<td><div class="rot">{t}</div></td>' for t in
                         ("Anforderungs-<br>ebene", "erfüllt", "teilweise", "nicht<br>erfüllt"))
               + '</tr></table></div>')

_HJ_LEGEND = ('<div class="legend"><i>Legende</i>: Anforderungsebene Grün = Hauptschule ( AE I ), '
              'Anforderungsebene Blau = Realschule ( AE II ), Anforderungsebene Rot = Gymnasium '
              '( AE III ), n.b. = nicht bewertet</div>')


# ---------------------------------------------------------------------------
# Sections
# ---------------------------------------------------------------------------

def _sections(data: Dict[str, Any], template_dir: Path, image_dir: Path) -> tuple[str, str, str]:
    """Return the HTML bodies for front (title + text), tables and back page."""
    fields = {k: _esc(v) for k, v in data.items() if isinstance(v, (str, int))}
    fields["logo"] = (image_dir / "Logotop_mit_ESM_zeugnis.png").resolve().as_uri()
    fields["stiftung"] = (image_dir / "Stiftung.png").resolve().as_uri()
    comment = rich_text(data["comment"])
    halbjahr = data["part_of_year"] == "Halbjahr"
    fields["remarks"] = "" if halbjahr and not comment else (
        f'<p class="tb">Bemerkungen:</p>\n    <div class="remarks" style="margin-top:6pt">{comment}</div>')

    def fill(name: str) -> str:
        return Template((template_dir / name).read_text(encoding="utf-8")).substitute(fields)

    if halbjahr:  # cover only, no report text
        front = fill("title.html")
        tables = f'<div class="hjbody" lang="de">{_HJ_COLUMNS}{_hj_tables(data)}{_HJ_LEGEND}</div>'
    else:
        front = fill("title.html") + f'<div class="text" lang="de">{rich_text(data["personal_text"])}</div>'
        tables = "".join(_subject_table(s) for s in data["subjects"])
    back = f'<div lang="de">{fill("back.html")}</div>'
    return _sentence_space(front), _sentence_space(tables), _sentence_space(back)


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

_cache: dict = {}


def _write_halbjahr(data, out_path, back, cover, inside, blank) -> str | None:
    """Page order for two-up printing on A3: back, cover, inside left, inside right."""
    pages = list(inside.pages)
    if len(pages) == 1:  # keep four pages so the sheet folds correctly
        pages += blank.pages
    cover.copy(list(back.pages) + list(cover.pages) + pages).write_pdf(out_path)
    warnings = []
    if len(back.pages) > 1 or len(inside.pages) > 2:
        warnings.append("Das Halbjahreszeugnis passt nicht auf 4 Seiten. Bitte Texte kürzen.")
    if data["personal_text"].strip():
        warnings.append("Der Zeugnistext wird im Halbjahreszeugnis nicht gedruckt.")
    return " ".join(warnings) or None


def render_pdf(data: Dict[str, Any], out_path: Path,
               template_dir: Path | None = None, image_dir: Path | None = None) -> str | None:
    """Render one student's Zeugnis to out_path.
    Returns a warning for the person exporting, or None."""
    from weasyprint import CSS, HTML, default_url_fetcher
    from weasyprint.text.fonts import FontConfiguration

    template_dir = (template_dir or Path.cwd() / "HtmlTemplate").resolve()
    image_dir = (image_dir or Path.cwd() / "TexTemplate").resolve()
    allowed = (template_dir.as_uri() + "/", image_dir.as_uri() + "/")

    def fetch(url: str, *args, **kwargs):
        # Only the bundled fonts and images — never anything from user content.
        if not url.startswith(allowed) or ".." in url:
            raise ValueError(f"blocked resource: {url}")
        return default_url_fetcher(url, *args, **kwargs)

    # Parsing the stylesheet and loading the fonts is done once per process.
    paths = [template_dir / "zeugnis.css", template_dir / "halbjahr.css"]
    key = tuple((str(p), p.stat().st_mtime_ns) for p in paths)
    if key not in _cache:
        fonts = FontConfiguration()
        _cache.clear()
        _cache[key] = ([CSS(filename=str(p), font_config=fonts, url_fetcher=fetch) for p in paths], fonts)
    (css, hj_css), fonts = _cache[key]
    halbjahr = data["part_of_year"] == "Halbjahr"
    sheets = [css, hj_css] if halbjahr else [css]

    def render(body: str, first_page: int):
        start = f"<style>@page :first {{ counter-reset: page {first_page} }}</style>"
        return HTML(string=f'<!DOCTYPE html><meta charset="utf-8">{start if first_page > 1 else ""}{body}',
                    base_url=str(template_dir) + "/", url_fetcher=fetch,
                    ).render(stylesheets=sheets, font_config=fonts)

    def padded(done: int, threshold: int, body: str):
        # done = pages rendered so far. The next section starts on page
        # max(done, threshold) + 1; the pages in between are numbered blanks.
        blanks = max(done, threshold) - done
        return render('<div class="blank"></div>' * blanks + body, done + 1)

    front_html, tables_html, back_html = _sections(data, template_dir, image_dir)
    if halbjahr:
        inside = render(tables_html, 1)
        return _write_halbjahr(data, out_path, render(back_html, 1), render(front_html, 1),
                               inside, render("", 1) if len(inside.pages) == 1 else None)
    front = render(front_html, 1)
    pages = list(front.pages)
    pages += padded(len(pages), _PAD_FRONT, tables_html).pages
    back_blanks = max(len(pages), _PAD_BACK) - len(pages)
    back = padded(len(pages), _PAD_BACK, back_html)
    pages += back.pages
    front.copy(pages).write_pdf(out_path)
    if len(back.pages) - back_blanks > 1:
        return "Bemerkungen zu lang: die Rückseite läuft auf eine zusätzliche Seite. Bitte kürzen."
    return None
