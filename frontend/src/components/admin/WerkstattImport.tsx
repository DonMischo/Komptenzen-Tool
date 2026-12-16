"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { adminApi } from "@/lib/api";
import { GRADE_OPTIONS, shownGrade } from "@/lib/grades";
import { cn } from "@/lib/utils";
import { AlertTriangle, CheckCircle, Upload } from "lucide-react";

interface Entry { werkstatt: string; quartal: string; grades: number[] }
interface Preview {
  warnings: string[];
  targets: Record<string, { label: string; own_row: boolean } | null>;
  classes: Record<string, { student_id: number; name: string; gb: boolean; current: Record<string, string> }[]>;
  rows: {
    last_name: string;
    first_name: string;
    class_name: string;
    student_id: number | null;
    subjects: { subject: string; grade: string; missing: boolean; entries: Entry[] }[];
  }[];
}
interface Result { written: number; unchanged: number; skipped: number; classes_without_selection: string[] }

// The Werkstatt-Tool's own scale, for showing where a suggestion comes from
const WERKSTATT_WORDS: Record<number, string> = { 1: "erfüllt", 2: "teilweise", 3: "nicht erfüllt" };
const OPTIONS = GRADE_OPTIONS.filter(([v]) => v !== "ne" && v !== "");
const gradeWord = (v: string) => GRADE_OPTIONS.find(([g]) => g === shownGrade(v))?.[1] ?? v;

const detail = (err: unknown, fallback: string) => {
  const d = (err as { response?: { data?: { detail?: unknown } } }).response?.data?.detail;
  return typeof d === "string" ? d : fallback;
};

export function WerkstattImport() {
  const qc = useQueryClient();
  const [file, setFile] = useState<unknown>(null);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [assigned, setAssigned] = useState<Record<number, number | null>>({});
  const [chosen, setChosen] = useState<Record<string, string>>({});
  const [overwrite, setOverwrite] = useState(false);
  const [ownRows, setOwnRows] = useState(false);
  const [onlyOpen, setOnlyOpen] = useState(false);
  const [result, setResult] = useState<Result | null>(null);

  const load = useMutation({
    mutationFn: async (data: unknown) =>
      (await adminApi.werkstattPreview(data)).data as Preview,
    onSuccess: (data) => {
      setPreview(data);
      setAssigned(Object.fromEntries(data.rows.map((r, i) => [i, r.student_id])));
      setChosen(Object.fromEntries(
        data.rows.flatMap((r, i) => r.subjects.map((s) => [`${i}:${s.subject}`, s.grade]))));
    },
    onError: (err) => toast.error(detail(err, "Die Datei ist kein Noten-Export aus dem Werkstatt-Tool.")),
  });

  const pick = async (picked: File | undefined) => {
    if (!picked) return;
    setPreview(null);
    setResult(null);
    try {
      const data = JSON.parse(await picked.text());
      setFile(data);
      load.mutate(data);
    } catch {
      toast.error("Die Datei ist kein JSON.");
    }
  };

  // One table line per pupil and subject
  const lines = (preview?.rows ?? []).flatMap((row, i) =>
    row.subjects.map((s, n) => {
      const studentId = assigned[i] ?? null;
      const student = preview!.classes[row.class_name]?.find((c) => c.student_id === studentId);
      const target = preview!.targets[s.subject];
      const grade = chosen[`${i}:${s.subject}`] ?? "";
      const current = student?.current[s.subject] ?? "";
      const usable = !!target && (!target.own_row || ownRows);
      const writes = usable && !!studentId && !!grade && current !== grade && (!current || overwrite);
      const open = !studentId || (!grade && !current) || s.missing || (!!current && !!grade && shownGrade(current) !== grade);
      return { i, first: n === 0, row, s, studentId, student, target, grade, current, usable, writes, open };
    }));

  const count = lines.filter((l) => l.writes).length;

  const apply = useMutation({
    mutationFn: async () => (await adminApi.werkstattApply({
      overwrite,
      own_rows: ownRows,
      items: lines
        .filter((l) => l.usable && l.studentId && l.grade)
        .map((l) => ({ student_id: l.studentId!, subject: l.s.subject, grade: l.grade })),
    })).data as Result,
    onSuccess: async (data) => {
      setResult(data);
      toast.success(`${data.written} Noten übernommen`);
      qc.invalidateQueries({ predicate: (q) => q.queryKey[0] !== "auth" });
      // Only the "Bisher" values changed: keep the assignments made by hand.
      setPreview((await adminApi.werkstattPreview(file)).data as Preview);
    },
    onError: (err) => toast.error(detail(err, "Übernahme fehlgeschlagen")),
  });

  const hasOwnRows = Object.values(preview?.targets ?? {}).some((t) => t?.own_row);
  const shown = onlyOpen ? lines.filter((l) => l.open) : lines;
  const td = "px-3 py-1.5 border-b align-top";

  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground max-w-2xl">
        Noten aus dem Werkstatt-Tool übernehmen: dort unter <strong>Noten-Export</strong> die Datei
        „JSON für Kompetenzen-Tool“ erstellen und hier auswählen. Gespeichert wird in die gerade gewählte
        Datenbank, erst nach „Übernehmen“.
      </p>

      <label className="inline-flex items-center gap-2 border px-4 py-2 rounded-md text-sm cursor-pointer hover:bg-muted">
        <Upload className="h-4 w-4" />
        {load.isPending ? "Wird gelesen…" : "JSON-Datei wählen"}
        <input
          type="file" accept="application/json,.json" className="sr-only"
          onChange={(e) => { pick(e.target.files?.[0]); e.target.value = ""; }}
        />
      </label>

      {preview?.warnings.map((w) => (
        <div key={w} className="flex items-start gap-2 bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-800">
          <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0" />{w}
        </div>
      ))}

      {result && (
        <div className="border rounded-lg p-3 text-sm space-y-1">
          <div className="flex items-center gap-2 text-green-700">
            <CheckCircle className="h-4 w-4" />
            {result.written} übernommen, {result.unchanged} unverändert, {result.skipped} ausgelassen.
          </div>
          {result.classes_without_selection.length > 0 && (
            <p className="text-amber-700">
              Für {result.classes_without_selection.join(", ")} sind noch keine Kompetenzen ausgewählt. Bitte dort
              auch die Werkstätten auswählen, sonst erscheinen die Noten nicht im Zeugnis.
            </p>
          )}
        </div>
      )}

      {preview && (
        <>
          <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm">
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={overwrite} onChange={(e) => setOverwrite(e.target.checked)} />
              Vorhandene Noten überschreiben
            </label>
            {hasOwnRows && (
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={ownRows} onChange={(e) => setOwnRows(e.target.checked)} />
                Kunst- und Musik-Werkstätten in die Fächer Kunst und Musik eintragen
              </label>
            )}
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={onlyOpen} onChange={(e) => setOnlyOpen(e.target.checked)} />
              Nur zu prüfende zeigen ({lines.filter((l) => l.open).length})
            </label>
          </div>

          <div className="border rounded-xl overflow-x-auto bg-white">
            <table className="text-sm w-full">
              <thead className="bg-muted/50">
                <tr>
                  {["Klasse", "Schüler*in", "Ziel im Zeugnis", "Werkstätten", "Bisher", "Übernehmen"].map((h) => (
                    <th key={h} className="text-left px-3 py-2 border-b font-medium">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {shown.map((l) => (
                  <tr key={`${l.i}:${l.s.subject}`} className={cn(l.open && "bg-amber-50")}>
                    <td className={td}>{l.row.class_name}</td>
                    <td className={td}>
                      {l.row.last_name}, {l.row.first_name}
                      {l.student?.gb && <span className="ml-1 text-xs text-muted-foreground">(GB: Zeugnis nutzt Text)</span>}
                      {l.row.student_id === null && l.first && (
                        <select
                          aria-label={`Zuordnung für ${l.row.first_name} ${l.row.last_name}`}
                          className="block border rounded px-1 py-0.5 mt-1 text-xs"
                          value={l.studentId ?? ""}
                          onChange={(e) => setAssigned((a) => ({ ...a, [l.i]: Number(e.target.value) || null }))}
                        >
                          <option value="">nicht gefunden – zuordnen…</option>
                          {preview.classes[l.row.class_name]?.map((c) => (
                            <option key={c.student_id} value={c.student_id}>{c.name}</option>
                          ))}
                        </select>
                      )}
                    </td>
                    <td className={td}>
                      {!l.target ? <span className="text-muted-foreground">kein Feld für {l.s.subject}</span>
                        : <span className={cn(!l.usable && "text-muted-foreground line-through")}>{l.target.label}</span>}
                    </td>
                    <td className={cn(td, "text-xs text-muted-foreground")}>
                      {l.s.entries.map((e) => (
                        <div key={`${e.quartal}-${e.werkstatt}`}>
                          {e.werkstatt} ({e.quartal}): {e.grades.map((g) => WERKSTATT_WORDS[g] ?? g).join(" / ") || "ohne Note"}
                        </div>
                      ))}
                    </td>
                    <td className={td}>{l.current ? gradeWord(l.current) : "–"}</td>
                    <td className={td}>
                      <select
                        aria-label={`Note ${l.s.subject} für ${l.row.first_name} ${l.row.last_name}`}
                        className="border rounded px-1 py-0.5 text-sm"
                        value={l.grade}
                        disabled={!l.usable}
                        onChange={(e) => setChosen((c) => ({ ...c, [`${l.i}:${l.s.subject}`]: e.target.value }))}
                      >
                        <option value="">nicht übernehmen</option>
                        {OPTIONS.map(([v, name]) => <option key={v} value={v}>{name}</option>)}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <button
            onClick={() => apply.mutate()}
            disabled={count === 0 || apply.isPending}
            className="bg-primary text-white px-4 py-2 rounded-md text-sm hover:bg-primary/90 disabled:opacity-40"
          >
            {apply.isPending ? "Wird übernommen…" : `${count} Noten übernehmen`}
          </button>
        </>
      )}
    </div>
  );
}
