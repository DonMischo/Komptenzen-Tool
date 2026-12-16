"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { stammdatenApi } from "@/lib/api";
import { QK } from "@/lib/queries";
import { useUnsavedGuard } from "@/lib/unsaved";
import { StudentBaseData } from "@/types/api";

type Edits = Record<number, Partial<StudentBaseData>>;

/** A class's base data plus the fields typed but not saved. Edits are kept apart
 *  from the server data, so a reload of that data cannot wipe them, and only
 *  changed fields are sent, so colleagues' changes are not overwritten. */
export function useStammdatenEdits(className: string, enabled = true) {
  const qc = useQueryClient();
  const [edits, setEdits] = useState<Edits>({});

  const { data, isLoading } = useQuery<StudentBaseData[]>({
    queryKey: QK.stammdaten(className),
    queryFn: () => stammdatenApi.list(className).then((r) => r.data),
    enabled: enabled && !!className,
  });

  const rows = (data ?? []).map((s) => ({ ...s, ...edits[s.id] }));

  const changes = (data ?? []).flatMap((s) => {
    const changed = Object.fromEntries(
      // an emptied birthday is not stored (the date stays), as before
      Object.entries(edits[s.id] ?? {}).filter(
        ([k, v]) => v !== s[k as keyof StudentBaseData] && !(k === "birthday" && !v)
      )
    ) as Partial<StudentBaseData>;
    return Object.keys(changed).length ? [{ id: s.id, changed }] : [];
  });
  const dirty = changes.length > 0;
  useUnsavedGuard(dirty);

  const save = useMutation({
    mutationFn: async () => {
      const sent = edits;
      const results = await Promise.allSettled(
        changes.map((c) => stammdatenApi.update(c.id, c.changed))
      );
      await qc.invalidateQueries({ queryKey: QK.stammdaten(className) });
      setEdits((prev) => {
        const next = { ...prev };
        changes.forEach((c, i) => {
          // keep what failed, and what was typed while saving
          if (results[i].status === "fulfilled" && next[c.id] === sent[c.id]) delete next[c.id];
        });
        return next;
      });
      const failed = results.find((r) => r.status === "rejected");
      if (failed) throw (failed as PromiseRejectedResult).reason;
    },
    onSuccess: () => toast.success("Stammdaten gespeichert"),
    onError: (e: unknown) => {
      // the server explains a rejected value; anything else gets the usual text
      const res = (e as { response?: { status?: number; data?: { detail?: string } } })?.response;
      toast.error((res?.status === 400 && res.data?.detail) || "Fehler beim Speichern");
    },
  });

  const update = (id: number, field: keyof StudentBaseData, value: unknown) =>
    setEdits((prev) => ({ ...prev, [id]: { ...prev[id], [field]: value } }));

  return { rows, isLoading, dirty, update, save, discard: () => setEdits({}) };
}
