# schemas.py — Pydantic request/response models for the FastAPI backend.
from __future__ import annotations

from datetime import date
from typing import Literal, Optional
from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

class LoginRequest(BaseModel):
    username: str
    password: str


class AuthSetupRequest(BaseModel):
    username: str
    password: str


class CreateUserRequest(BaseModel):
    username: str
    password: str
    role: str = "lehrer"


class AuthStatusResponse(BaseModel):
    authenticated: bool
    username: Optional[str]
    needs_setup: bool
    role: Optional[str] = None


# ---------------------------------------------------------------------------
# Databases / Setup
# ---------------------------------------------------------------------------

class DatabaseListResponse(BaseModel):
    databases: list[str]
    current: Optional[str]


class DatabaseCreateRequest(BaseModel):
    name: str


class DatabaseSelectRequest(BaseModel):
    name: str


class DatabaseSuggestResponse(BaseModel):
    suggested: str


class SchemaStatusResponse(BaseModel):
    db_name: str
    schema_ready: bool
    student_count: int


# ---------------------------------------------------------------------------
# Backups
# ---------------------------------------------------------------------------

class DumpItem(BaseModel):
    filename: str
    created: str   # ISO 8601, seconds precision
    size: int      # bytes


class DumpListResponse(BaseModel):
    db: str
    dumps: list[DumpItem]


class BackupRunResponse(BaseModel):
    db: str
    created: Optional[str]   # filename of the new dump, or null if skipped


class RestoreRequest(BaseModel):
    db: str
    filename: str


class ReportDayResponse(BaseModel):
    report_day: Optional[str]   # "DD.MM.YYYY" or null
    school_year: str
    is_endjahr: bool


class ReportDayUpdateRequest(BaseModel):
    report_day: str             # "DD.MM.YYYY"


class StudentImportResponse(BaseModel):
    added: int
    updated: int
    removed: int
    errors: list[str]


class StudentFieldChange(BaseModel):
    field: str   # human-readable field name
    old: str
    new: str


class StudentDiffRow(BaseModel):
    name: str
    school_class: str
    action: str                          # "add" | "update" | "remove"
    changes: list[StudentFieldChange]    # populated for "update" only


class StudentPreviewResponse(BaseModel):
    to_add: list[StudentDiffRow]
    to_update: list[StudentDiffRow]      # only rows that actually change
    to_remove: list[StudentDiffRow]
    unchanged: int
    errors: list[str]


# ---------------------------------------------------------------------------
# Classes / Subjects
# ---------------------------------------------------------------------------

class ClassListResponse(BaseModel):
    classes: list[str]


class SubjectListResponse(BaseModel):
    subjects: list[str]


class BlockListResponse(BaseModel):
    blocks: list[str]


# ---------------------------------------------------------------------------
# Competences
# ---------------------------------------------------------------------------

class CustomCompetenceItem(BaseModel):
    id: int
    text: str


class CompetenceRow(BaseModel):
    competence_id: int
    topic_name: str
    text: str
    selected: bool


class TopicGroup(BaseModel):
    topic_name: str
    topic_id: int
    competences: list[CompetenceRow]
    custom_competences: list[CustomCompetenceItem]


class CompetenceListResponse(BaseModel):
    class_name: str
    subject: str
    block: str
    topics: list[TopicGroup]


class CompetenceSaveRequest(BaseModel):
    class_name: str
    changes: list[tuple[int, bool]]


class ToggleTopicRequest(BaseModel):
    class_name: str
    topic_id: int
    value: bool


class CustomCompetenceCreate(BaseModel):
    class_name: str
    topic_id: int
    text: str


# ---------------------------------------------------------------------------
# Grade Matrix (Schülerdaten)
# ---------------------------------------------------------------------------

class GradeMatrixColumn(BaseModel):
    topic_id: int
    label: str


class GradeMatrixRow(BaseModel):
    student_id: int
    last_name: str
    first_name: str
    niveau: Optional[str] = None  # None in a save request: leave unchanged
    grades: dict[str, str]      # str(topic_id) → grade value; a save sends changed ones only
    student_type: str = "normal"  # "normal" | "lb" | "gb"


class GradeMatrixResponse(BaseModel):
    columns: list[GradeMatrixColumn]
    rows: list[GradeMatrixRow]


class GradeMatrixSaveRequest(BaseModel):
    class_name: str
    subject: str
    rows: list[GradeMatrixRow]


# ---------------------------------------------------------------------------
# Stammdaten (Student Base Data)
# ---------------------------------------------------------------------------

class StudentBaseData(BaseModel):
    id: int
    last_name: str
    first_name: str
    birthday: Optional[str]     # "DD.MM.YYYY"
    days_absent_excused: int
    days_absent_unexcused: int
    lessons_absent_excused: int
    lessons_absent_unexcused: int
    remarks: str
    lb: bool
    gb: bool
    report_text: str


class StudentBaseDataUpdate(BaseModel):
    birthday: Optional[str] = None
    days_absent_excused: Optional[int] = None
    days_absent_unexcused: Optional[int] = None
    lessons_absent_excused: Optional[int] = None
    lessons_absent_unexcused: Optional[int] = None
    remarks: Optional[str] = None
    lb: Optional[bool] = None
    gb: Optional[bool] = None


class ReportTextUpdate(BaseModel):
    report_text: str


class RemarksUpdate(BaseModel):
    remarks: str


# ---------------------------------------------------------------------------
# Overview
# ---------------------------------------------------------------------------

class CompetenceStatusItem(BaseModel):
    name: str
    selected_count: int
    custom_count: int
    total_count: int


class CompetenceStatusResponse(BaseModel):
    subjects: list[CompetenceStatusItem]


class SubjectGradeStatus(BaseModel):
    has_niveau: bool
    grades_given: int
    total_grades: int
    is_text_mode: bool = False   # True for LB subjects where grades are free text


class StudentGradeStatus(BaseModel):
    student_id: int
    last_name: str
    first_name: str
    lb: bool
    gb: bool
    has_report_text: bool
    subjects: dict[str, SubjectGradeStatus]
    wahlpflicht: dict[str, SubjectGradeStatus]


class GradeStatusResponse(BaseModel):
    students: list[StudentGradeStatus]
    relevant_subjects: list[str]
    wahlpflicht_subjects: list[str]
    wp_no_niveau: list[str]
    no_niveau_subjects: list[str]


class CustomCompetenceGroup(BaseModel):
    subject: str
    topic_id: int
    topic_name: str
    customs: list[CustomCompetenceItem]


class CustomCompetenceUpdateRequest(BaseModel):
    text: str


# ---------------------------------------------------------------------------
# Admin / Export
# ---------------------------------------------------------------------------

class UserOut(BaseModel):
    id: int
    username: str
    role: str


class AdminStudentItem(BaseModel):
    id: int
    last_name: str
    first_name: str
    class_name: str


class ExportPrepareRequest(BaseModel):
    student_ids: list[int]
    classroom: str
    engine: Literal["html", "latex"] = "html"


class ExportPrepareResponse(BaseModel):
    job_id: str
    cl_dir: str
    total: int


class CompetenceSyncDiff(BaseModel):
    subjects_added:        list[str]
    subjects_removed:      list[str]
    topics_added:          list[str]
    topics_removed:        list[str]
    competences_added:     int
    competences_removed:   int
    class_selections_lost: int
    grades_lost:           int
    custom_competences_lost: int = 0
    niveaus_lost:            int = 0
    has_changes:           bool
    has_removals:          bool


# ---------------------------------------------------------------------------
# Import from the Werkstatt-Tool (JSON format "werkstatt-noten")
# ---------------------------------------------------------------------------

class WerkstattEntry(BaseModel):
    werkstatt: str
    quartal: str
    grades: list[int]


class WerkstattSubjectCell(BaseModel):
    grade: Optional[int] = None  # None: nothing graded, or the grades differ
    missing: bool = False
    entries: list[WerkstattEntry] = []


class WerkstattStudent(BaseModel):
    last_name: str
    first_name: str
    class_name: str
    subjects: dict[str, WerkstattSubjectCell]


class WerkstattFile(BaseModel):
    format: Literal["werkstatt-noten"]
    version: Literal[1]
    school_year: str
    term: Literal["hj", "ej"]
    students: list[WerkstattStudent]


class WerkstattApplyItem(BaseModel):
    student_id: int
    subject: str                        # Werkstatt subject, e.g. "Musik"
    grade: Literal["1", "3", "4"]


class WerkstattApplyRequest(BaseModel):
    items: list[WerkstattApplyItem]
    overwrite: bool = False             # replace grades that are already entered
    own_rows: bool = False              # half-year: Kunst/Musik go into the subject's row


class WerkstattApplyResponse(BaseModel):
    written: int
    unchanged: int
    skipped: int
    classes_without_selection: list[str]
