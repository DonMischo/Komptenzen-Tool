from __future__ import annotations
"""export.py – rev‑8 (syntax‑fixed)
===================================
* Keeps all logic from rev‑7 *plus* LB long‑text handling.
* Fixes the stray ``if long_level_text`` (missing colon) that caused the
  SyntaxError.
* `_compile_selected` now **always** recompiles the basenames passed in
  (fresh PDFs every click) and then updates `.compiled` purely as
  history.
"""

import json
import shutil
import subprocess
import sys
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

from sqlalchemy.orm import Session
from sqlalchemy import select

import report_html
from competence_data import HJ_BLOCK
from html_to_latex import escape_plain, html_to_latex
from db_helpers import _AutoSes, hj_rows
from db_schema import (
    ENGINE,
    Student,
    Grade,
    SchoolYear,
    SchoolClass,
    ClassCompetence,
    CustomCompetence,
    Subject,
)

# ---------------------------------------------------------------------------
# Helpers / filenames -------------------------------------------------------
# ---------------------------------------------------------------------------

def _slug(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return "_".join("".join(c for c in nfkd.lower() if c.isalnum() or c == " ").split())


def _root_dir(sy: SchoolYear, classroom: str = "") -> Path:
    year  = sy.report_day.year if sy.report_day else int(sy.name.split("/")[1])
    term  = "EJ" if sy.endjahr else "HJ"
    base  = Path.home() / "Zeugnisse" / f"{year}-{term}"
    d     = base / classroom if classroom else base
    d.mkdir(parents=True, exist_ok=True)
    return d


def _reprint_subdir(sy: SchoolYear) -> str | None:
    """Name of the reprint subfolder, or None when exporting on/before the
    report day.

    Corrections made *after* the official Zeugnisday must not overwrite the
    printed originals, so their PDFs go into a dated ``reprintYYYYMMDD``
    subfolder of the term folder (e.g. ``2026-EJ/reprint20260815``; the date is
    the day of reprinting).
    """
    if sy.report_day and date.today() > sy.report_day:
        return f"reprint{date.today():%Y%m%d}"
    return None


def _copy_template(dst: Path) -> None:
    src = Path.cwd() / "TexTemplate"
    if not src.exists():
        raise FileNotFoundError("TexTemplate directory missing.")
    for itm in src.iterdir():
        tgt = dst / itm.name
        if itm.is_dir():
            shutil.copytree(itm, tgt, dirs_exist_ok=True)
        else:
            shutil.copy2(itm, tgt)

# ---------------------------------------------------------------------------
# Lua serializer ------------------------------------------------------------
# ---------------------------------------------------------------------------

def _lua(obj: Any, ind: int = 0) -> str:
    sp = " " * ind
    if isinstance(obj, dict):
        if not obj:
            return "{}"
        body = ",\n".join(f"{sp}  {k} = {_lua(v, ind+2)}" for k, v in obj.items())
        return f"{{\n{body},\n{sp}}}"
    if isinstance(obj, list):
        if not obj:
            return "{}"
        body = ",\n".join(_lua(v, ind+2) for v in obj)
        return f"{{\n{body},\n{sp}}}"
    if isinstance(obj, str):
        esc = obj.replace("\\", "\\\\")
        esc = esc.replace("\n", "\\\\")
        esc = esc.replace("\r", "\\r")
        esc = esc.replace("'", "\\'")
        return f"'{esc}'"
    return json.dumps(obj)

# ---------------------------------------------------------------------------
# Grade helper --------------------------------------------------------------
# ---------------------------------------------------------------------------

def _numeric_or_str(val: str | None) -> int | str | None:
    if val is None:
        return None
    txt = str(val).strip().replace(",", ".")
    try:
        f = float(txt)
        if f.is_integer() and 0 <= int(f) <= 9:
            return int(f)
    except ValueError:
        pass
    return txt

# ---------------------------------------------------------------------------
# Text helpers for level long‑text -----------------------------------------
# ---------------------------------------------------------------------------

def _latex_escape_body(txt: str) -> str:
    # replace blank lines with vspace and single breaks with \
    import re, textwrap
    txt = escape_plain(textwrap.dedent(txt.replace("\r\n", "\n")).strip())
    txt = re.sub(r"\n{2,}", r"\\vspace{1em}\\newline ", txt)
    return txt.replace("\n", r"\\")


def format_level_text(txt: str) -> str:
    return r"{\setstretch{1.15}" + _latex_escape_body(txt) + "}"


# Special niveau codes → LaTeX text rendered by myZeugnisTableSimple
_SPECIAL_NIVEAU: Dict[str, str] = {
    "ne":  "nicht erteilt",
    "HJ2": "wird im 2.~Halbjahr belegt",
}

# ---------------------------------------------------------------------------
# Student → Lua -------------------------------------------------------------
# ---------------------------------------------------------------------------

def _selected_comp_ids(ses: Session, class_row: SchoolClass) -> Set[int]:
    return {
        cc.competence_id
        for cc in ses.query(ClassCompetence)
                     .filter_by(class_id=class_row.id, selected=True)
                     .all()
    }


def _has_grade(subj: Subject, grade_map: Dict[int, Any]) -> bool:
    return any(grade_map.get(tp.id) not in (None, "", " ") for tp in subj.topics)


WP_SUBJECTS = {
    "Wahlpflichtbereich - Französisch",
    "Wahlpflichtbereich - Spanisch",
    "Wahlpflichtbereich - Darstellen und Gestalten",
    "Wahlpflichtbereich - Natur und Technik",
}

SUBJECT_ORDER = [
    "Deutsch",
    "Mathematik",
    "Englisch",
    "Wahlpflichtbereich - Französisch",
    "Wahlpflichtbereich - Spanisch",
    "Wahlpflichtbereich - Darstellen und Gestalten",
    "Wahlpflichtbereich - Natur und Technik",
    "MNT - Projekt Lutherpark",
    "Technisches Werken",
    "Medienbildung und Informatik",
    "Geografie",
    "Chemie",
    "Physik",
    "Biologie",
    "Geschichte",
    "Evangelische Religionslehre",
    "Sport",
    "Werkstätten",
    "Mitarbeit und Verhalten",
]
_SUBJECT_RANK = {name: i for i, name in enumerate(SUBJECT_ORDER)}


def _student_data(stu: Student, sy: SchoolYear, sel_comp: Set[int], ses: Session) -> Dict[str, Any]:
    """Everything a Zeugnis needs, independent of the output engine: rich text
    stays TipTap HTML / plain text, "level" is a grade number or the raw text."""
    data: Dict[str, Any] = {
        "first_name": stu.first_name,
        "last_name": stu.last_name,
        "classRoom": stu.school_class.name if stu.school_class else "",
        "date_of_birth": stu.birthday.strftime("%d.%m.%Y") if stu.birthday else "",
        "school_year": sy.name,
        "part_of_year": "Endjahr" if sy.endjahr else "Halbjahr",
        "report_date": sy.report_day.strftime("%d.%m.%Y") if sy.report_day else "",
        "personal_text": stu.report_text or "",
        "comment": stu.remarks or "",
        "absenceDaysTotal": (stu.days_absent_excused or 0) + (stu.days_absent_unexcused or 0),
        "absenceDaysUnauthorized": stu.days_absent_unexcused or 0,
        "absenceHoursTotal": (stu.lessons_absent_excused or 0) + (stu.lessons_absent_unexcused or 0),
        "absenceHoursUnauthorized": stu.lessons_absent_unexcused or 0,
        "lb": bool(stu.lb),
        "gb": bool(stu.gb),
        "subjects": [],
    }

    grade_map = {g.topic_id: _numeric_or_str(g.value) for g in ses.query(Grade).filter_by(student_id=stu.id)}

    # Custom competences for this class, grouped by topic_id
    custom_by_topic: Dict[int, List[str]] = {}
    for cc in ses.query(CustomCompetence).filter_by(class_id=stu.school_class.id):
        custom_by_topic.setdefault(cc.topic_id, []).append(cc.text)

    want_wp = stu.school_class.name.startswith("7")

    for link in stu.subjects:
        subj = link.subject
        raw_level = link.niveau.strip() if link.niveau else ""
        is_special = raw_level in _SPECIAL_NIVEAU
        is_html    = raw_level.startswith("<")
        long_level_text = is_special or is_html or len(raw_level) > 3

        level_val: Any = raw_level if long_level_text else _numeric_or_str(raw_level)
        has_grade = _has_grade(subj, grade_map)

        if want_wp:
            is_wp = subj.name in WP_SUBJECTS
            if is_wp:
                # LB/GB: niveau holds the WP text; regular: grades are the signal
                attended = bool(raw_level) if (stu.lb or stu.gb) else has_grade
                if not attended:
                    continue
            elif not (has_grade or raw_level):
                continue

        export_comp = not stu.gb and not long_level_text
        topics_out: List[Dict[str, Any]] = []
        if not sy.endjahr:
            # Halbjahr: the catalogue rows, always all of them.
            if not (has_grade or raw_level):
                continue
            if export_comp:
                topics_out = [{"title": text, "grade": grade_map.get(tp.id, ""), "competences": []}
                              for tp, text in hj_rows(subj.name, ses, stu.school_class.name)]
        elif export_comp:
            for tp in (t for t in subj.topics if t.block != HJ_BLOCK):
                if sel_comp and all(c.id not in sel_comp for c in tp.competences) and tp.id not in custom_by_topic:
                    continue
                competences_list = [
                    {"description": c.text} for c in tp.competences
                    if not sel_comp or c.id in sel_comp
                ]
                for custom_text in custom_by_topic.get(tp.id, []):
                    competences_list.append({"description": custom_text})
                topics_out.append({
                    "title": tp.name,
                    "grade": grade_map.get(tp.id, ""),
                    "competences": competences_list,
                })

        data["subjects"].append({
            "name": subj.name,
            "level": level_val if level_val is not None else "",
            "topics": [] if stu.gb else topics_out,
        })

    data["subjects"].sort(key=lambda s: _SUBJECT_RANK.get(s["name"], 999))
    return data


def _latex_level(level: Any) -> Any:
    """Turn a free-text level into the LaTeX the template prints."""
    if not isinstance(level, str):
        return level
    if level in _SPECIAL_NIVEAU:
        return _SPECIAL_NIVEAU[level]
    if level.startswith("<"):
        # \parskip=4pt: with \parindent=0 (document default) paragraph
        # breaks are otherwise invisible; this keeps them visible in the
        # tabularray X[l] cell without affecting surrounding content.
        return (
            r"{\setstretch{1.15}\setlength{\parskip}{4pt}"
            + html_to_latex(level) + "}"
        )
    return format_level_text(level) if len(level) > 3 else escape_plain(level)


def _student_to_lua(stu: Student, sy: SchoolYear, sel_comp: Set[int], ses: Session) -> str:
    data = _student_data(stu, sy, sel_comp, ses)
    for field in ("first_name", "last_name", "classRoom"):
        data[field] = escape_plain(data[field])
    data["personal_text"] = html_to_latex(data["personal_text"], par_mode=True)
    data["comment"] = html_to_latex(data["comment"], par_mode=True)
    for subject in data["subjects"]:
        subject["level"] = _latex_level(subject["level"])
    return "student = " + _lua(data) + "\nreturn student\n"

# ---------------------------------------------------------------------------
# File + TeX generation -----------------------------------------------------
# ---------------------------------------------------------------------------

def _name_slug(stu: Student) -> str:
    return f"{_slug(stu.last_name)}_{_slug(stu.first_name)}"


def _basename(stu: Student, peers: List[Student] | None = None) -> str:
    """File name of a pupil's report. Pupils sharing a name with one of `peers`
    (default: their class) get the birthday added, so they cannot overwrite
    each other's file."""
    base = _name_slug(stu)
    if peers is None:
        peers = list(stu.school_class.students) if stu.school_class else []
    namesakes = [p for p in peers if p.id != stu.id and _name_slug(p) == base]
    if not namesakes:
        return base
    if stu.birthday and all(p.birthday != stu.birthday for p in namesakes):
        return f"{base}_{stu.birthday:%Y%m%d}"
    return f"{base}_{stu.id}"


def _write_student_files(stu: Student, sy: SchoolYear, cl_dir: Path, template: str,
                         sel_comp: Set[int], ses: Session,
                         peers: List[Student] | None = None) -> str:
    base = _basename(stu, peers)
    (cl_dir / f"{base}.lua").write_text(_student_to_lua(stu, sy, sel_comp, ses), encoding="utf-8")
    tex = template.replace('require("studentdata")', f'require("{base}")')
    tex = tex.replace("studentdata.lua", f"{base}.lua")  # fallback for \input style
    (cl_dir / f"{base}.tex").write_text(tex, encoding="utf-8")
    return base


def _write_student_json(stu: Student, sy: SchoolYear, cl_dir: Path,
                        sel_comp: Set[int], ses: Session,
                        peers: List[Student] | None = None) -> str:
    """Input file for the HTML engine (counterpart of the .lua/.tex pair)."""
    base = _basename(stu, peers)
    data = _student_data(stu, sy, sel_comp, ses)
    (cl_dir / f"{base}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return base

# ---------------------------------------------------------------------------
# TeX compilation -----------------------------------------------------------
# ---------------------------------------------------------------------------

def _lualatex_exe() -> str:
    return "lualatex.exe" if sys.platform.startswith("win") else "lualatex"


def _compile_tex(class_dir: Path, base: str, out_subdir: str | None = None) -> Path:
    tex = class_dir / f"{base}.tex"
    if out_subdir:
        # Reprints live directly in the term folder (class_dir's parent), not
        # under the class folder. Compile from class_dir so the template's
        # ../../ paths still resolve, but redirect pdf/aux/log one level up to
        # keep the printed original untouched.
        out_dir = class_dir.parent / out_subdir
        out_dir.mkdir(parents=True, exist_ok=True)
        pdf = out_dir / f"{base}.pdf"
    else:
        pdf = tex.with_suffix(".pdf")
    if not tex.exists():
        return pdf
    cmd = [_lualatex_exe(), "-interaction=nonstopmode", "-halt-on-error"]
    if out_subdir:
        cmd.append(f"-output-directory=../{out_subdir}")
    cmd.append(tex.name)
    subprocess.run(cmd, cwd=class_dir, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                   timeout=300)
    return pdf


def _overflow_warning(pdf: Path) -> str | None:
    """LaTeX only notes in its log that a page's content did not fit."""
    try:
        log = pdf.with_suffix(".log").read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    if "Overfull \\vbox" not in log:
        return None
    return "Inhalt zu lang: eine Seite läuft über den Rand und wird abgeschnitten. Bitte kürzen."


def _compile_selected(class_dir: Path, basenames: List[str],
                      out_subdir: str | None = None) -> Tuple[List[Path], Dict[str, str]]:
    """Returns (compiled_pdfs, errors) where errors maps basename → stderr."""
    cache = class_dir / ".compiled"
    done: Set[str] = set(cache.read_text().splitlines()) if cache.exists() else set()
    compiled: List[Path] = []
    errors: Dict[str, str] = {}

    for base in basenames:
        try:
            pdf = _compile_tex(class_dir, base, out_subdir)
            compiled.append(pdf)
            done.add(base)
        except subprocess.CalledProcessError as err:
            stderr = err.stderr.decode(errors="ignore")
            stdout = err.stdout.decode(errors="ignore") if err.stdout else ""
            errors[base] = stderr or stdout or f"lualatex exited with code {err.returncode}"
        except FileNotFoundError:
            errors[base] = "lualatex nicht gefunden – ist texlive-luatex installiert?"

    cache.write_text("\n".join(sorted(done)))
    return compiled, errors

# ---------------------------------------------------------------------------
# Public API ----------------------------------------------------------------
# ---------------------------------------------------------------------------

def prepare_export(student_ids: List[int], classroom: str,
                   ses: Session | None = None,
                   engine: str = "latex") -> Tuple[Path, List[str], str | None]:
    """Generate the input files for students (.json for the HTML engine,
    .lua/.tex for LaTeX); return (cl_dir, basenames, reprint_subdir)
    for compilation. reprint_subdir is the dated subfolder for post-Zeugnisday
    reprints, or None for a normal export."""
    with _AutoSes(ses, ENGINE) as ses:
        sy = ses.query(SchoolYear).order_by(SchoolYear.id.desc()).first()
        if not sy:
            raise RuntimeError("Kein Schuljahreintrag gefunden.")
        if engine == "latex" and not sy.endjahr:
            raise RuntimeError("Halbjahreszeugnisse gibt es nur mit der HTML-Engine.")
        class_row = ses.query(SchoolClass).filter_by(name=classroom).first()
        if not class_row:
            raise RuntimeError(f"Klasse {classroom} nicht gefunden.")

        sel_comp = _selected_comp_ids(ses, class_row)
        cl_dir = _root_dir(sy, classroom)
        reprint = _reprint_subdir(sy)
        if engine == "latex":
            src_template = Path.cwd() / "TexTemplate" / "Zeugnis.tex"
            if not src_template.exists():
                raise FileNotFoundError(
                    "TexTemplate/Zeugnis.tex nicht gefunden. "
                    "Bitte die LaTeX-Vorlage in das TexTemplate-Verzeichnis legen."
                )
            template_tex = src_template.read_text(encoding="utf-8")
            _copy_template(cl_dir.parent.parent)

        # Reprints of all classes share one folder, so compare names school-wide.
        peers = ses.query(Student).all() if reprint else None
        bases: List[str] = []
        for stu in (
            ses.query(Student)
            .filter(Student.id.in_(student_ids))
            .order_by(Student.last_name, Student.first_name)
        ):
            if engine == "latex":
                base = _write_student_files(stu, sy, cl_dir, template_tex, sel_comp, ses, peers)
            else:
                base = _write_student_json(stu, sy, cl_dir, sel_comp, ses, peers)
            bases.append(base)

    return cl_dir, bases, reprint


def _render_html(class_dir: Path, base: str,
                 out_subdir: str | None = None) -> Tuple[Path, str | None]:
    out_dir = class_dir.parent / out_subdir if out_subdir else class_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf = out_dir / f"{base}.pdf"
    data = json.loads((class_dir / f"{base}.json").read_text(encoding="utf-8"))
    warning = report_html.render_pdf(data, pdf)
    return pdf, warning


def compile_one(cl_dir: Path, base: str, out_subdir: str | None = None,
                engine: str = "latex") -> Tuple[Path | None, str | None, str | None]:
    """Build a single student's PDF.
    Returns (pdf_path, error_or_None, warning_or_None)."""
    if engine == "html":
        try:
            pdf, warning = _render_html(cl_dir, base, out_subdir)
            return pdf, None, warning
        except Exception as err:  # report per student, keep the batch running
            return None, f"{type(err).__name__}: {err}", None
    try:
        pdf = _compile_tex(cl_dir, base, out_subdir)
        return pdf, None, _overflow_warning(pdf)
    except subprocess.CalledProcessError as err:
        stderr = err.stderr.decode(errors="ignore")
        stdout = err.stdout.decode(errors="ignore") if err.stdout else ""
        if "Dimension too large" in stdout:
            return None, "Ein Text ist für LaTeX zu lang (Dimension too large). Bitte kürzen.", None
        return None, stderr or stdout or f"lualatex exited with code {err.returncode}", None
    except subprocess.TimeoutExpired:
        return None, "lualatex nach 5 Minuten abgebrochen.", None
    except FileNotFoundError:
        return None, "lualatex nicht gefunden – ist texlive-luatex installiert?", None


def export_students(student_ids: List[int], classroom: str) -> Tuple[Dict[str, str], List[Path], Dict[str, str]]:
    """Generate Lua/TeX for given students and compile new PDFs.
    Returns (lua_path_map, compiled_pdf_paths)."""
    with Session(ENGINE) as ses:
        sy = ses.query(SchoolYear).order_by(SchoolYear.id.desc()).first()
        if not sy:
            raise RuntimeError("No SchoolYear row found")
        class_row = ses.query(SchoolClass).filter_by(name=classroom).first()
        if not class_row:
            raise RuntimeError(f"Class {classroom} not found")

        sel_comp = _selected_comp_ids(ses, class_row)

        cl_dir = _root_dir(sy, classroom)
        reprint = _reprint_subdir(sy)
        src_template = Path.cwd() / "TexTemplate" / "Zeugnis.tex"
        if not src_template.exists():
            raise FileNotFoundError(
                "TexTemplate/Zeugnis.tex nicht gefunden. "
                "Bitte die LaTeX-Vorlage in das TexTemplate-Verzeichnis legen."
            )
        template_tex = src_template.read_text(encoding="utf-8")
        _copy_template(cl_dir.parent.parent)

        lua_map: Dict[str, str] = {}
        bases: List[str] = []
        for stu in (
            ses.query(Student)
            .filter(Student.id.in_(student_ids))
            .order_by(Student.last_name, Student.first_name)
        ):
            base = _write_student_files(stu, sy, cl_dir, template_tex, sel_comp, ses)
            bases.append(base)
            lua_map[base] = str(cl_dir / f"{base}.lua")

        compiled, errors = _compile_selected(cl_dir, bases, reprint)
        return lua_map, compiled, errors


if __name__ == "__main__":
    m, pdfs, errors = export_students([], "5a")
    print(len(m), "Lua files", len(pdfs), "PDF built")
