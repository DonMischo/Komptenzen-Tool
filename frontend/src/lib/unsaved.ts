"use client";

// Which parts of the app currently hold input that is not saved yet.
import { useEffect } from "react";

const dirty = new Set<symbol>();

/** Register unsaved input: the browser then warns on reload/close, and
 *  confirmDiscard() asks before the app navigates away from it. */
export function useUnsavedGuard(isDirty: boolean) {
  useEffect(() => {
    if (!isDirty) return;
    const key = Symbol();
    const warn = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = "";
    };
    dirty.add(key);
    window.addEventListener("beforeunload", warn);
    return () => {
      dirty.delete(key);
      window.removeEventListener("beforeunload", warn);
    };
  }, [isDirty]);
}

/** True when there is nothing to lose or the user agrees to lose it. */
export function confirmDiscard(): boolean {
  return dirty.size === 0 || window.confirm("Es gibt ungespeicherte Änderungen. Verwerfen?");
}
