"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { Check, Pencil, PlusCircle, RotateCcw, Trash2, X } from "lucide-react";
import { competenceApi } from "@/lib/api";
import { TopicGroup } from "@/types/api";

// Mirrors HJ_EDITABLE and HJ_SPARE_ROWS in backend/competence_data.py
const EDITABLE = ["Deutsch", "Mathematik", "Englisch"];
const isSpare = (t: TopicGroup) => t.topic_name.startsWith("Zusatzzeile ");

interface Props {
  topics: TopicGroup[];
  subject: string;
  className: string;
  onChanged: () => void;
}

// The rows of the half-year report: always all printed; a class's own text is
// stored as the row's custom competence.
export function HalbjahrRows({ topics, subject, className, onChanged }: Props) {
  // null = nothing open, "new" = adding a row, otherwise the topic being edited
  const [editing, setEditing] = useState<number | "new" | null>(null);
  const [text, setText] = useState("");

  const editable = EDITABLE.includes(subject);
  const rows = topics.filter((t) => !isSpare(t) || t.custom_competences.length > 0);
  const freeRow = topics.find((t) => isSpare(t) && t.custom_competences.length === 0);

  const done = (message: string) => () => {
    setEditing(null);
    onChanged();
    toast.success(message);
  };
  const saveMutation = useMutation({
    mutationFn: async () => {
      const topicId = editing === "new" ? freeRow!.topic_id : (editing as number);
      await competenceApi.addCustom(className, topicId, text.trim()); // replaces an existing text
    },
    onSuccess: done("Zeile gespeichert"),
    onError: () => toast.error("Fehler beim Speichern"),
  });
  const removeMutation = useMutation({
    mutationFn: (id: number) => competenceApi.deleteCustom(id),
    onSuccess: done("Gespeichert"),
    onError: () => toast.error("Fehler beim Speichern"),
  });

  const open = (target: number | "new", value: string) => {
    setEditing(target);
    setText(value);
  };

  const form = (
    <form
      className="flex flex-1 items-center gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        if (text.trim()) saveMutation.mutate();
      }}
    >
      <input
        autoFocus
        value={text}
        onChange={(e) => setText(e.target.value)}
        maxLength={70}
        aria-label="Zeilentext"
        className="flex-1 border rounded px-2 py-1 text-sm"
      />
      <button type="submit" disabled={!text.trim() || saveMutation.isPending} title="Speichern"
        className="text-green-700 disabled:opacity-40">
        <Check className="h-4 w-4" />
      </button>
      <button type="button" onClick={() => setEditing(null)} title="Abbrechen" className="text-muted-foreground">
        <X className="h-4 w-4" />
      </button>
    </form>
  );

  return (
    <div className="space-y-2">
      <p className="text-sm text-muted-foreground">
        Diese Zeilen stehen im Halbjahreszeugnis der Klasse {className}.
        {!editable && " In diesem Fach sind sie fest vorgegeben."}
      </p>
      <ul className="border rounded-xl divide-y">
        {rows.map((t) => {
          const own = t.custom_competences[0];
          const label = own?.text ?? t.topic_name;
          return (
            <li key={t.topic_id} className="flex items-center gap-2 px-4 py-2 text-sm">
              {editing === t.topic_id ? form : (
                <>
                  <span className="flex-1">
                    {label}
                    {own && !isSpare(t) && (
                      <span className="ml-2 text-xs text-muted-foreground">Standard: {t.topic_name}</span>
                    )}
                  </span>
                  {editable && (
                    <button onClick={() => open(t.topic_id, label)} title="Text ändern"
                      className="text-muted-foreground hover:text-primary">
                      <Pencil className="h-4 w-4" />
                    </button>
                  )}
                  {own && !isSpare(t) && (
                    <button onClick={() => removeMutation.mutate(own.id)} title="Standardtext wiederherstellen"
                      className="text-muted-foreground hover:text-primary">
                      <RotateCcw className="h-4 w-4" />
                    </button>
                  )}
                  {own && isSpare(t) && (
                    <button
                      onClick={() => {
                        if (window.confirm(`Zeile „${label}“ und die dafür eingetragenen Noten der Klasse ${className} löschen?`)) {
                          removeMutation.mutate(own.id);
                        }
                      }}
                      title="Zeile löschen"
                      className="text-muted-foreground hover:text-red-600"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </>
              )}
            </li>
          );
        })}
        {editing === "new" && <li className="flex px-4 py-2">{form}</li>}
      </ul>
      {editable && freeRow && editing !== "new" && (
        <button onClick={() => open("new", "")} className="flex items-center gap-2 text-sm text-primary">
          <PlusCircle className="h-4 w-4" />
          Zeile hinzufügen
        </button>
      )}
    </div>
  );
}
