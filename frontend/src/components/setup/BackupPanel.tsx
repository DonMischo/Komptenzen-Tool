"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { backupApi, DumpItem } from "@/lib/api";
import { QK } from "@/lib/queries";
import { Download, DatabaseBackup, RotateCcw, AlertTriangle } from "lucide-react";

function fmtSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function fmtDate(iso: string): string {
  const d = new Date(iso);
  return isNaN(d.getTime()) ? iso : d.toLocaleString("de-DE");
}

export function BackupPanel() {
  const qc = useQueryClient();
  const activeDb = typeof window !== "undefined" ? localStorage.getItem("activeDb") ?? "" : "";
  const [confirmRestore, setConfirmRestore] = useState<string | null>(null);

  const { data, isLoading } = useQuery<{ db: string; dumps: DumpItem[] }>({
    queryKey: QK.dumps(activeDb),
    queryFn: () => backupApi.list(activeDb).then((r) => r.data),
    enabled: !!activeDb,
  });

  const runMutation = useMutation({
    mutationFn: () => backupApi.run(),
    onSuccess: (r) => {
      qc.invalidateQueries({ queryKey: QK.dumps(activeDb) });
      toast.success(r.data.created ? `Dump erstellt: ${r.data.created}` : "Dump erstellt");
    },
    onError: () => toast.error("Dump fehlgeschlagen"),
  });

  const restoreMutation = useMutation({
    mutationFn: (filename: string) => backupApi.restore(activeDb, filename),
    onSuccess: () => {
      setConfirmRestore(null);
      qc.invalidateQueries();
      toast.success("Datenbank wiederhergestellt");
    },
    onError: () => toast.error("Wiederherstellung fehlgeschlagen"),
  });

  const download = (filename: string) => {
    fetch(backupApi.downloadUrl(activeDb, filename), { credentials: "include" })
      .then((res) => {
        if (!res.ok) throw new Error("Download fehlgeschlagen");
        return res.blob();
      })
      .then((blob) => {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = filename;
        a.click();
      })
      .catch((e) => toast.error(String(e)));
  };

  const dumps = data?.dumps ?? [];

  return (
    <div className="bg-white rounded-xl border p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-lg">Backup &amp; Wiederherstellung</h3>
        <button
          onClick={() => runMutation.mutate()}
          disabled={!activeDb || runMutation.isPending}
          className="flex items-center gap-2 bg-primary text-white text-sm px-3 py-1.5 rounded-md hover:bg-primary/90 disabled:opacity-40"
        >
          <DatabaseBackup className="h-4 w-4" />
          {runMutation.isPending ? "Erstelle…" : "Dump jetzt erstellen"}
        </button>
      </div>

      {!activeDb ? (
        <p className="text-sm text-muted-foreground">Keine Datenbank ausgewählt.</p>
      ) : isLoading ? (
        <p className="text-sm text-muted-foreground">Laden…</p>
      ) : dumps.length === 0 ? (
        <p className="text-sm text-muted-foreground">Noch keine Dumps für {activeDb} vorhanden.</p>
      ) : (
        <ul className="divide-y border rounded-md">
          {dumps.map((d) => (
            <li key={d.filename} className="flex items-center gap-3 px-3 py-2 text-sm">
              <div className="flex-1 min-w-0">
                <span className="font-mono truncate block">{d.filename}</span>
                <span className="text-xs text-muted-foreground">
                  {fmtDate(d.created)} · {fmtSize(d.size)}
                </span>
              </div>
              <button
                onClick={() => download(d.filename)}
                className="flex items-center gap-1 text-xs text-blue-600 hover:underline"
              >
                <Download className="h-3.5 w-3.5" /> Herunterladen
              </button>
              {confirmRestore === d.filename ? (
                <span className="flex items-center gap-2 text-xs">
                  <span className="text-amber-700">überschreibt {activeDb}!</span>
                  <button
                    onClick={() => restoreMutation.mutate(d.filename)}
                    disabled={restoreMutation.isPending}
                    className="text-red-600 font-medium"
                  >
                    Ja, laden
                  </button>
                  <button onClick={() => setConfirmRestore(null)} className="text-muted-foreground">
                    Abbrechen
                  </button>
                </span>
              ) : (
                <button
                  onClick={() => setConfirmRestore(d.filename)}
                  className="flex items-center gap-1 text-xs text-amber-700 hover:underline"
                >
                  <RotateCcw className="h-3.5 w-3.5" /> Laden
                </button>
              )}
            </li>
          ))}
        </ul>
      )}

      <p className="flex items-start gap-2 text-xs text-muted-foreground">
        <AlertTriangle className="h-3.5 w-3.5 mt-0.5 shrink-0 text-amber-600" />
        Automatische Dumps werden täglich erstellt (nur bei Änderungen). Aufbewahrung: letzte
        30&nbsp;Tage, Monatserste, immer die letzten 7 – gelöscht nach 12&nbsp;Jahren.
      </p>
    </div>
  );
}
