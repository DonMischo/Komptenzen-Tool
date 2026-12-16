"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { getActiveDb, setActiveDb, setupApi } from "@/lib/api";
import { QK } from "@/lib/queries";
import { DatabaseListResponse } from "@/types/api";
import { PlusCircle, Trash2, Check, AlertTriangle } from "lucide-react";

export function DatabasePanel() {
  const qc = useQueryClient();
  const [newName, setNewName] = useState("");
  const [term, setTerm] = useState<"hj" | "ej">("hj");
  const [showCreate, setShowCreate] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<string | null>(null);
  const [deleteInput, setDeleteInput] = useState("");

  const { data, isLoading } = useQuery<DatabaseListResponse>({
    queryKey: QK.databases,
    queryFn: () => setupApi.listDatabases().then((r) => r.data),
  });

  const { data: suggest } = useQuery({
    queryKey: ["suggest", term],
    queryFn: () => setupApi.suggestDatabase(term).then((r) => r.data),
  });

  const activeDb = getActiveDb();

  const selectMutation = useMutation({
    mutationFn: (name: string) => setupApi.selectDatabase(name),
    onSuccess: (_, name) => {
      setActiveDb(name);
      qc.resetQueries({ predicate: (q) => q.queryKey[0] !== "auth" });
      toast.success(`Datenbank ${name} ausgewählt`);
    },
    onError: () => toast.error("Fehler beim Auswählen der Datenbank"),
  });

  const createMutation = useMutation({
    mutationFn: (name: string) => setupApi.createDatabase(name),
    onSuccess: (_, name) => {
      setActiveDb(name);
      qc.resetQueries({ predicate: (q) => q.queryKey[0] !== "auth" });
      setShowCreate(false);
      setNewName("");
      toast.success(`Datenbank ${name} erstellt`);
    },
    onError: (e: unknown) => {
      const msg =
        (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? "Fehler";
      toast.error(msg);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (name: string) => setupApi.deleteDatabase(name),
    onSuccess: (_, name) => {
      if (getActiveDb() === name) setActiveDb(null);
      qc.resetQueries({ predicate: (q) => q.queryKey[0] !== "auth" });
      setConfirmDelete(null);
      setDeleteInput("");
      toast.success(`Datenbank ${name} gelöscht`);
    },
    onError: () => toast.error("Löschen fehlgeschlagen"),
  });

  const databases: string[] = data?.databases ?? [];

  return (
    <div className="bg-white rounded-xl border p-5 space-y-4">
      <h3 className="font-semibold text-lg">Datenbanken</h3>

      {isLoading ? (
        <p className="text-sm text-muted-foreground">Laden…</p>
      ) : databases.length === 0 ? (
        <p className="text-sm text-muted-foreground">Keine Report-Datenbanken vorhanden.</p>
      ) : (
        <ul className="space-y-2">
          {databases.map((db) => (
            <li key={db} className="flex items-center gap-3 border rounded-md px-3 py-2">
              <span className="flex-1 text-sm font-mono">{db}</span>
              {db === activeDb && (
                <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded-full flex items-center gap-1">
                  <Check className="h-3 w-3" /> Aktiv
                </span>
              )}
              {db !== activeDb && (
                <button
                  onClick={() => selectMutation.mutate(db)}
                  className="text-xs text-muted-foreground hover:text-foreground underline"
                >
                  Auswählen
                </button>
              )}
              <button
                onClick={() => { setConfirmDelete(db); setDeleteInput(""); }}
                className="text-muted-foreground hover:text-red-600"
                title="Datenbank löschen"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </li>
          ))}
        </ul>
      )}

      {/* Create new */}
      {showCreate ? (
        <div className="border rounded-md p-3 space-y-3 bg-muted/30">
          <div className="flex gap-2">
            <select
              value={term}
              onChange={(e) => {
                setTerm(e.target.value as "hj" | "ej");
                setNewName("");
              }}
              className="border rounded px-2 py-1 text-sm"
            >
              <option value="hj">Halbjahr (hj)</option>
              <option value="ej">Endjahr (ej)</option>
            </select>
            <input
              type="text"
              value={newName || suggest?.suggested || ""}
              onChange={(e) => setNewName(e.target.value)}
              placeholder={suggest?.suggested}
              className="flex-1 border rounded px-2 py-1 text-sm font-mono"
            />
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => createMutation.mutate(newName || suggest?.suggested || "")}
              disabled={createMutation.isPending}
              className="bg-primary text-white text-sm px-3 py-1.5 rounded-md hover:bg-primary/90 disabled:opacity-50"
            >
              Erstellen
            </button>
            <button onClick={() => setShowCreate(false)} className="text-sm text-muted-foreground hover:text-foreground">
              Abbrechen
            </button>
          </div>
        </div>
      ) : (
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground underline"
        >
          <PlusCircle className="h-4 w-4" /> Neue Datenbank anlegen
        </button>
      )}

      {/* Delete confirmation modal — requires typing DELETE */}
      {confirmDelete && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 space-y-4">
            <div className="flex items-center gap-3 text-red-600">
              <AlertTriangle className="h-7 w-7 shrink-0" />
              <h3 className="font-bold text-lg">Datenbank unwiderruflich löschen</h3>
            </div>
            <p className="text-sm text-foreground">
              Die Datenbank <span className="font-mono font-semibold">{confirmDelete}</span> und
              <strong> alle darin enthaltenen Schüler-, Noten- und Kompetenzdaten</strong> werden
              dauerhaft gelöscht. Dieser Vorgang kann <strong>nicht</strong> rückgängig gemacht
              werden. (Vorhandene Dumps bleiben erhalten.)
            </p>
            <div className="space-y-1">
              <label className="text-sm font-medium">
                Zum Bestätigen <span className="font-mono font-bold">DELETE</span> eingeben:
              </label>
              <input
                type="text"
                value={deleteInput}
                onChange={(e) => setDeleteInput(e.target.value)}
                autoFocus
                placeholder="DELETE"
                className="w-full border-2 rounded-md px-3 py-2 text-sm font-mono tracking-widest uppercase focus:border-red-500 outline-none"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button
                onClick={() => { setConfirmDelete(null); setDeleteInput(""); }}
                className="text-sm px-3 py-1.5 rounded-md border hover:bg-muted"
              >
                Abbrechen
              </button>
              <button
                onClick={() => deleteMutation.mutate(confirmDelete)}
                disabled={deleteInput !== "DELETE" || deleteMutation.isPending}
                className="text-sm px-3 py-1.5 rounded-md bg-red-600 text-white font-medium hover:bg-red-700 disabled:opacity-40 disabled:cursor-not-allowed"
              >
                Endgültig löschen
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
