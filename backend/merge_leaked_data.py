# merge_leaked_data.py
# ---------------------------------------------------------------------------
"""
One-off recovery: merge teacher edits that leaked into the 'postgres' maintenance
DB (old-code bug) into the correct report DB.

Rows are matched by NATURAL KEY, never by id (ids differ between databases):
  students            (last_name, first_name, birthday)
  subjects            name
  classes             name
  topics              (subject.name, name, block)
  competences         (subject.name, topic.name, block, text)

Merge policy — ADDITIVE, never destructive:
  * fill a target field only when the target is empty/default and the source
    has a value;
  * never overwrite an existing non-default target value — such cases are
    reported as CONFLICTS for manual review;
  * insert rows missing in the target (grades, niveaus, custom competences,
    students); competence selections are UNIONed (a selection is never removed).

Dry run by default. Pass --apply to commit.

Run it with the backend image (has all deps + reaches the db):
  docker compose run --rm -v "$PWD/backend:/backend" backend \
    python merge_leaked_data.py --target reports_2025_26_ej
review the report, then re-run with --apply.
"""
from __future__ import annotations

import argparse
from collections import defaultdict

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from db_schema import (
    _pg_base_url, Student, Subject, Topic, Competence, SchoolClass,
    ClassCompetence, CustomCompetence, StudentSubject, Grade,
)

ABSENCE_FIELDS = [
    "days_absent_excused", "days_absent_unexcused",
    "lessons_absent_excused", "lessons_absent_unexcused",
]


def _engine(db_name: str):
    return create_engine(f"{_pg_base_url()}/{db_name}", future=True)


def _blank(v) -> bool:
    return v is None or (isinstance(v, str) and not v.strip())


def run(source: str, target: str, apply: bool) -> None:
    if source == target:
        raise SystemExit("source and target must differ")

    src = Session(_engine(source))
    tgt = Session(_engine(target))

    stats: dict[str, int] = defaultdict(int)
    conflicts: list[str] = []

    # ---- target lookups (natural key -> ORM object) -----------------------
    t_students = {(s.last_name, s.first_name, s.birthday): s for s in tgt.query(Student).all()}
    t_subj = {s.name: s for s in tgt.query(Subject).all()}
    t_class = {c.name: c for c in tgt.query(SchoolClass).all()}
    t_topic = {(tp.subject.name, tp.name, tp.block): tp for tp in tgt.query(Topic).all()}
    t_comp = {
        (c.topic.subject.name, c.topic.name, c.topic.block, c.text): c
        for c in tgt.query(Competence).all()
    }
    t_custom = {(cc.class_id, cc.topic_id, cc.text) for cc in tgt.query(CustomCompetence).all()}

    src_class_name = {c.id: c.name for c in src.query(SchoolClass).all()}

    def target_class(name: str | None):
        if not name:
            return None
        c = t_class.get(name)
        if c is None:
            c = SchoolClass(name=name)
            tgt.add(c)
            tgt.flush()
            t_class[name] = c
        return c

    # ---- students (scalar fields) -----------------------------------------
    for s in src.query(Student).all():
        who = f"{s.last_name}, {s.first_name} ({s.birthday})"
        key = (s.last_name, s.first_name, s.birthday)
        ts = t_students.get(key)

        if ts is None:
            ts = Student(
                last_name=s.last_name, first_name=s.first_name, birthday=s.birthday,
                school_class=target_class(s.school_class.name if s.school_class else None),
                report_text=s.report_text, remarks=s.remarks, lb=s.lb, gb=s.gb,
                **{f: getattr(s, f) for f in ABSENCE_FIELDS},
            )
            tgt.add(ts)
            tgt.flush()
            t_students[key] = ts
            stats["students_inserted"] += 1
            continue

        stats["students_matched"] += 1

        for f in ABSENCE_FIELDS:
            cur, sv = getattr(ts, f) or 0, getattr(s, f) or 0
            if cur == 0 and sv != 0:
                setattr(ts, f, sv); stats["absence_filled"] += 1
            elif cur != 0 and sv != 0 and cur != sv:
                conflicts.append(f"[student.{f}] {who}: keep {cur}, source has {sv}")
                stats["conflicts"] += 1

        for f in ("report_text", "remarks"):
            cur, sv = getattr(ts, f), getattr(s, f)
            if _blank(cur) and not _blank(sv):
                setattr(ts, f, sv); stats["text_filled"] += 1
            elif not _blank(cur) and not _blank(sv) and cur != sv:
                conflicts.append(f"[student.{f}] {who}: target and source differ (kept target)")
                stats["conflicts"] += 1

        for f in ("lb", "gb"):
            if getattr(s, f) and not getattr(ts, f):
                setattr(ts, f, True); stats["lbgb_filled"] += 1

    # ---- niveaus (student_subject) ----------------------------------------
    for ss in src.query(StudentSubject).all():
        st = t_students.get((ss.student.last_name, ss.student.first_name, ss.student.birthday))
        subj = t_subj.get(ss.subject.name)
        if st is None or subj is None:
            stats["niveau_unresolved"] += 1
            continue
        cur = tgt.query(StudentSubject).filter_by(student_id=st.id, subject_id=subj.id).first()
        if cur is None:
            tgt.add(StudentSubject(student=st, subject=subj, niveau=ss.niveau))
            stats["niveau_inserted"] += 1
        elif _blank(cur.niveau) and not _blank(ss.niveau):
            cur.niveau = ss.niveau; stats["niveau_filled"] += 1
        elif not _blank(cur.niveau) and not _blank(ss.niveau) and cur.niveau != ss.niveau:
            conflicts.append(f"[niveau] {ss.student.last_name}/{ss.subject.name}: "
                             f"keep {cur.niveau!r}, source {ss.niveau!r}")
            stats["conflicts"] += 1

    # ---- grades -----------------------------------------------------------
    for g in src.query(Grade).all():
        st = t_students.get((g.student.last_name, g.student.first_name, g.student.birthday))
        tp = t_topic.get((g.topic.subject.name, g.topic.name, g.topic.block))
        if st is None or tp is None:
            stats["grades_unresolved"] += 1
            continue
        cur = tgt.query(Grade).filter_by(student_id=st.id, topic_id=tp.id).first()
        if cur is None:
            if not _blank(g.value):
                tgt.add(Grade(student_id=st.id, topic_id=tp.id, value=g.value))
                stats["grades_inserted"] += 1
        elif _blank(cur.value) and not _blank(g.value):
            cur.value = g.value; stats["grades_filled"] += 1
        elif not _blank(cur.value) and not _blank(g.value) and cur.value != g.value:
            conflicts.append(f"[grade] {g.student.last_name}/{g.topic.name}: "
                             f"keep {cur.value!r}, source {g.value!r}")
            stats["conflicts"] += 1

    # ---- competence selections (union) ------------------------------------
    for cc in src.query(ClassCompetence).all():
        if not cc.selected:
            continue
        cls = t_class.get(cc.school_class.name)
        comp = t_comp.get((cc.competence.topic.subject.name, cc.competence.topic.name,
                           cc.competence.topic.block, cc.competence.text))
        if cls is None or comp is None:
            stats["selection_unresolved"] += 1
            continue
        cur = tgt.query(ClassCompetence).filter_by(class_id=cls.id, competence_id=comp.id).first()
        if cur is None:
            tgt.add(ClassCompetence(class_id=cls.id, competence_id=comp.id, selected=True))
            stats["selections_inserted"] += 1
        elif not cur.selected:
            cur.selected = True; stats["selections_enabled"] += 1

    # ---- custom competences ----------------------------------------------
    for cu in src.query(CustomCompetence).all():
        cls = t_class.get(src_class_name.get(cu.class_id))
        tp = t_topic.get((cu.topic.subject.name, cu.topic.name, cu.topic.block))
        if cls is None or tp is None:
            stats["custom_unresolved"] += 1
            continue
        k = (cls.id, tp.id, cu.text)
        if k not in t_custom:
            tgt.add(CustomCompetence(text=cu.text, topic_id=tp.id, class_id=cls.id))
            t_custom.add(k)
            stats["custom_inserted"] += 1

    # ---- report -----------------------------------------------------------
    print(f"\n{'APPLY' if apply else 'DRY-RUN'}: merge {source!r} -> {target!r}\n" + "-" * 60)
    for k in sorted(stats):
        print(f"  {k:24} {stats[k]}")
    if conflicts:
        print(f"\n  CONFLICTS ({len(conflicts)}) — target kept, review manually:")
        for c in conflicts[:50]:
            print(f"    - {c}")
        if len(conflicts) > 50:
            print(f"    … and {len(conflicts) - 50} more")
    print("-" * 60)

    if apply:
        tgt.commit()
        print("Changes COMMITTED.\n")
    else:
        tgt.rollback()
        print("Dry run — no changes written. Re-run with --apply to commit.\n")

    src.close()
    tgt.close()


def main() -> None:
    ap = argparse.ArgumentParser(description="Merge leaked maintenance-DB data into a report DB.")
    ap.add_argument("--source", default="postgres", help="source DB (default: postgres)")
    ap.add_argument("--target", required=True, help="target report DB, e.g. reports_2025_26_ej")
    ap.add_argument("--apply", action="store_true", help="commit changes (default: dry run)")
    args = ap.parse_args()
    run(args.source, args.target, args.apply)


if __name__ == "__main__":
    main()
