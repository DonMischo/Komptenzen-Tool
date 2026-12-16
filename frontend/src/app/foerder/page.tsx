"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { AppShell } from "@/components/layout/AppShell";
import { competenceApi, stammdatenApi, studentsApi } from "@/lib/api";
import { NiveauSelect, isNiveauCustom, NIVEAU_OPTIONS } from "@/components/schuelerdaten/NiveauSelect";
import { RichTextEditorModal } from "@/components/stammdaten/RichTextEditorModal";
import { Save, Pencil, ChevronDown, ChevronRight } from "lucide-react";
import { confirmDiscard, useUnsavedGuard } from "@/lib/unsaved";
import { GRADE_OPTIONS, shownGrade } from "@/lib/grades";

interface LbTopic {
  topic_id: number;
  label: string;
  grade: string;
}

interface LbSubject {
  name: string;
  niveau: string;
  topics: LbTopic[];
}

interface LbProfile {
  student_id: number;
  first_name: string;
  last_name: string;
  class_name: string;
  student_type: "lb" | "gb";
  subjects: LbSubject[];
}

// What is shown for one subject
interface SubjectState {
  niveau: string;
  grades: Record<string, string>; // topic_id → grade
}

// What the teacher changed; everything else stays server data
type Edit = { niveau?: string; grades: Record<string, string> };

function RichTextCell({ value, label, onChange }: { value: string; label: string; onChange: (html: string) => void }) {
  const [open, setOpen] = useState(false);
  const isEmpty = !value || value === "<p></p>";
  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="flex items-center gap-1.5 text-xs border rounded px-2 py-1 hover:bg-muted transition-colors w-full max-w-[300px] text-left"
      >
        <Pencil className="h-3 w-3 shrink-0 text-muted-foreground" />
        <span className={`truncate ${isEmpty ? "text-muted-foreground italic" : ""}`}>
          {isEmpty ? "Text eingeben…" : value.replace(/<[^>]+>/g, " ").trim().slice(0, 60)}
        </span>
      </button>
      <RichTextEditorModal
        title={label}
        initialHtml={value}
        open={open}
        onSave={(html) => { onChange(html); setOpen(false); }}
        onClose={() => setOpen(false)}
      />
    </>
  );
}

function SubjectBlock({
  subj,
  studentType,
  state,
  onChange,
}: {
  subj: LbSubject;
  studentType: "lb" | "gb";
  state: SubjectState;
  onChange: (next: SubjectState) => void;
}) {
  const isGb = studentType === "gb";
  const isTextMode = isGb || isNiveauCustom(state.niveau);

  return (
    <div className="border rounded-xl p-4 space-y-3">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <h3 className="font-semibold text-sm">{subj.name}</h3>
        {isGb ? (
          <RichTextCell
            value={state.niveau}
            label={`Niveau – ${subj.name}`}
            onChange={(html) => onChange({ ...state, niveau: html })}
          />
        ) : (
          <NiveauSelect
            value={state.niveau}
            studentName={subj.name}
            onChange={(v) => onChange({ ...state, niveau: v })}
          />
        )}
      </div>

      {!isTextMode && subj.topics.length > 0 && (
        <table className="text-sm w-full border-collapse">
          <thead>
            <tr className="bg-muted/40">
              <th className="text-left px-2 py-1 text-xs font-medium border-b">Thema</th>
              <th className="text-left px-2 py-1 text-xs font-medium border-b w-32">Note</th>
            </tr>
          </thead>
          <tbody>
            {subj.topics.map((t, ri) => (
              <tr key={t.topic_id} className={ri % 2 === 0 ? "bg-white" : "bg-muted/20"}>
                <td className="px-2 py-1 border-b text-xs">{t.label}</td>
                <td className="px-2 py-1 border-b">
                  <select
                    value={shownGrade(state.grades[String(t.topic_id)] ?? "")}
                    onChange={(e) =>
                      onChange({
                        ...state,
                        grades: { ...state.grades, [String(t.topic_id)]: e.target.value },
                      })
                    }
                    className="w-28 border rounded px-1 py-0.5 text-xs focus:outline-none focus:ring-1 focus:ring-primary"
                  >
                    {GRADE_OPTIONS.map(([value, label]) => (
                      <option key={value} value={value}>{label}</option>
                    ))}
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {isTextMode && subj.name !== "Lebenspraxis" && (
        <p className="text-xs text-muted-foreground italic">
          Freitext-Modus — Themenurteile werden nicht erfasst.
        </p>
      )}
    </div>
  );
}

function CollapsibleSubjectBlock({
  subj, studentType, state, onChange,
}: {
  subj: LbSubject;
  studentType: "lb" | "gb";
  state: SubjectState;
  onChange: (next: SubjectState) => void;
}) {
  const hasData = !!state.niveau || Object.values(state.grades).some((g) => g !== "");
  const [open, setOpen] = useState(hasData);

  return (
    <div className={`border rounded-xl overflow-hidden ${hasData ? "border-primary/50 bg-primary/5" : ""}`}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center justify-between px-4 py-2.5 text-sm font-medium hover:bg-muted/40 transition-colors"
      >
        <span className={hasData ? "text-primary" : "text-muted-foreground"}>{subj.name}</span>
        <span className="flex items-center gap-2">
          {hasData && <span className="text-xs text-primary font-normal">Daten vorhanden</span>}
          {open ? <ChevronDown className="h-4 w-4 text-muted-foreground" /> : <ChevronRight className="h-4 w-4 text-muted-foreground" />}
        </span>
      </button>
      {open && (
        <div className="px-4 pb-4 pt-1 border-t">
          <SubjectBlock subj={subj} studentType={studentType} state={state} onChange={onChange} />
        </div>
      )}
    </div>
  );
}

function SaveButton({ onClick, isPending }: { onClick: () => void; isPending: boolean }) {
  return (
    <button
      onClick={onClick}
      disabled={isPending}
      className="flex items-center gap-2 bg-primary text-white px-4 py-2 rounded-md text-sm hover:bg-primary/90 disabled:opacity-40"
    >
      <Save className="h-4 w-4" />
      {isPending ? "Speichern…" : "Speichern"}
    </button>
  );
}

export default function FoerderPage() {
  const [selectedClass, setSelectedClass] = useState("");
  const [selectedStudentId, setSelectedStudentId] = useState<number | null>(null);
  const [edits, setEdits] = useState<Record<string, Edit>>({});
  const qc = useQueryClient();

  const { data: classesData } = useQuery<{ classes: string[] }>({
    queryKey: ["classes"],
    queryFn: () => competenceApi.classes().then((r) => r.data),
  });

  const { data: studentsData } = useQuery({
    queryKey: ["stammdaten", selectedClass],
    queryFn: () => stammdatenApi.list(selectedClass).then((r) => r.data),
    enabled: !!selectedClass,
  });

  const lbGbStudents = (studentsData as { id: number; last_name: string; first_name: string; lb: boolean; gb: boolean }[] | undefined)
    ?.filter((s) => s.lb || s.gb) ?? [];

  const { data: profile, isLoading: profileLoading } = useQuery<LbProfile>({
    queryKey: ["lb-profile", selectedStudentId],
    queryFn: () => studentsApi.lbProfile(selectedStudentId!).then((r) => r.data),
    enabled: selectedStudentId !== null,
  });

  // Server data with the edits on top, and per subject what differs from it
  const subjectStates: Record<string, SubjectState> = {};
  const changed: Record<string, { niveau: string | null; grades: Record<string, string> }> = {};
  for (const s of profile?.subjects ?? []) {
    const stored: Record<string, string> = Object.fromEntries(
      s.topics.map((t) => [String(t.topic_id), t.grade])
    );
    const state = {
      niveau: edits[s.name]?.niveau ?? s.niveau,
      grades: { ...stored, ...edits[s.name]?.grades },
    };
    subjectStates[s.name] = state;
    changed[s.name] = {
      niveau: state.niveau !== s.niveau ? state.niveau : null,
      grades: Object.fromEntries(Object.entries(state.grades).filter(([k, v]) => v !== (stored[k] ?? ""))),
    };
  }
  useUnsavedGuard(
    Object.values(changed).some((c) => c.niveau !== null || Object.keys(c.grades).length > 0)
  );

  const saveMutation = useMutation({
    mutationFn: async () => {
      if (!profile) return;
      const sent = edits;
      // Save each subject via the existing matrix endpoint; every subject is
      // sent so the pupil stays linked to it, but only with changed values.
      for (const subj of profile.subjects) {
        const row = {
          student_id: profile.student_id,
          last_name: profile.last_name,
          first_name: profile.first_name,
          ...changed[subj.name],
          student_type: profile.student_type,
        };
        await studentsApi.saveMatrix(profile.class_name, subj.name, [row]);
      }
      await qc.invalidateQueries({ queryKey: ["lb-profile", profile.student_id] });
      setEdits((current) => (current === sent ? {} : current));
    },
    onSuccess: () => toast.success("Gespeichert"),
    onError: () => toast.error("Fehler beim Speichern"),
  });

  const handleSubjectChange = (name: string, next: SubjectState) => {
    setEdits((prev) => {
      const before = subjectStates[name];
      const edit: Edit = { ...prev[name], grades: { ...prev[name]?.grades } };
      if (next.niveau !== before.niveau) edit.niveau = next.niveau;
      for (const [topic, grade] of Object.entries(next.grades)) {
        if (grade !== before.grades[topic]) edit.grades[topic] = grade;
      }
      return { ...prev, [name]: edit };
    });
  };

  return (
    <AppShell>
      <div className="space-y-4 max-w-3xl">
        <h2 className="text-2xl font-bold">LB/GB – Förderung</h2>

        {/* Filters */}
        <div className="flex gap-3 flex-wrap">
          <select
            value={selectedClass}
            onChange={(e) => {
              if (!confirmDiscard()) return;
              setEdits({});
              setSelectedClass(e.target.value);
              setSelectedStudentId(null);
            }}
            className="border rounded px-3 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-primary"
          >
            <option value="">Klasse wählen…</option>
            {classesData?.classes.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>

          {selectedClass && (
            <select
              value={selectedStudentId ?? ""}
              onChange={(e) => {
                if (!confirmDiscard()) return;
                setEdits({});
                setSelectedStudentId(e.target.value ? Number(e.target.value) : null);
              }}
              className="border rounded px-3 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-primary"
            >
              <option value="">Schüler/in wählen…</option>
              {lbGbStudents.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.last_name}, {s.first_name} ({s.gb ? "GB" : "LB"})
                </option>
              ))}
            </select>
          )}
        </div>

        {selectedClass && lbGbStudents.length === 0 && !profileLoading && (
          <p className="text-sm text-muted-foreground">Keine LB/GB-Schüler in dieser Klasse.</p>
        )}

        {profileLoading && (
          <p className="text-sm text-muted-foreground animate-pulse">Laden…</p>
        )}

        {profile && (
          <>
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-lg">
                  {profile.last_name}, {profile.first_name}
                </h3>
                <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                  profile.student_type === "gb"
                    ? "bg-orange-700/20 text-orange-700"
                    : "bg-green-800/20 text-green-800"
                }`}>
                  {profile.student_type === "gb" ? "GB" : "LB"}
                </span>
              </div>
              <SaveButton onClick={() => saveMutation.mutate()} isPending={saveMutation.isPending} />
            </div>

            <div className="space-y-3">
              {profile.subjects
                .filter((s) => !s.name.startsWith("Wahlpflichtbereich"))
                .map((subj) => (
                  <SubjectBlock
                    key={`${selectedStudentId}|${subj.name}`}
                    subj={subj}
                    studentType={profile.student_type}
                    state={subjectStates[subj.name]}
                    onChange={(next) => handleSubjectChange(subj.name, next)}
                  />
                ))}
            </div>

            {profile.subjects.some((s) => s.name.startsWith("Wahlpflichtbereich")) && (
              <div className="space-y-2">
                <h4 className="text-sm font-semibold text-muted-foreground uppercase tracking-wide">Wahlpflichtbereich</h4>
                {profile.subjects
                  .filter((s) => s.name.startsWith("Wahlpflichtbereich"))
                  .map((subj) => (
                    <CollapsibleSubjectBlock
                      key={`${selectedStudentId}|${subj.name}`}
                      subj={subj}
                      studentType={profile.student_type}
                      state={subjectStates[subj.name]}
                      onChange={(next) => handleSubjectChange(subj.name, next)}
                    />
                  ))}
              </div>
            )}

            <SaveButton onClick={() => saveMutation.mutate()} isPending={saveMutation.isPending} />
          </>
        )}
      </div>
    </AppShell>
  );
}
