"use client";

import { useEffect } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { stammdatenApi } from "@/lib/api";
import { QK } from "@/lib/queries";
import { RichTextEditorModal } from "./RichTextEditorModal";

interface Props {
  studentId: number;
  studentName: string;
  onClose: () => void;
}

export function ReportTextEditor({ studentId, studentName, onClose }: Props) {
  // Always load the current text before editing: a cached or missing one would
  // overwrite the real text on save.
  const { data, isError } = useQuery({
    queryKey: QK.reportText(studentId),
    queryFn: () => stammdatenApi.getReportText(studentId).then((r) => r.data),
    gcTime: 0,
    staleTime: Infinity,
  });
  useEffect(() => {
    if (isError) {
      toast.error("Text konnte nicht geladen werden");
      onClose();
    }
  }, [isError]); // eslint-disable-line react-hooks/exhaustive-deps

  const saveMutation = useMutation({
    mutationFn: (html: string) => stammdatenApi.saveReportText(studentId, html),
    onSuccess: () => {
      toast.success("Zeugnistext gespeichert");
      onClose();
    },
    onError: () => toast.error("Fehler beim Speichern"),
  });

  if (!data) return null;

  return (
    <RichTextEditorModal
      title={`Zeugnistext — ${studentName}`}
      initialHtml={data.report_text ?? ""}
      open
      saving={saveMutation.isPending}
      onSave={(html) => saveMutation.mutate(html)}
      onClose={onClose}
    />
  );
}
