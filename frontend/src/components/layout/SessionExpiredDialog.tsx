"use client";

import { useEffect, useRef, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { authApi, SESSION_EXPIRED } from "@/lib/api";
import { AuthStatusResponse } from "@/types/api";

/** An expired session must not throw away the page and what was typed on it:
 *  show a login dialog on top instead of leaving for /login. */
export function useSessionExpiry(auth: AuthStatusResponse | undefined) {
  const qc = useQueryClient();
  const [expired, setExpired] = useState(false);
  const user = useRef<string | null>(null);
  const loggingOut = useRef(false);
  if (auth?.authenticated) user.current = auth.username ?? "";

  useEffect(() => {
    const onExpired = () => setExpired(true);
    window.addEventListener(SESSION_EXPIRED, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED, onExpired);
  }, []);

  return {
    /** Call when nobody is logged in; false means: go to the login page. */
    keepPage() {
      if (user.current === null || loggingOut.current) return false;
      setExpired(true);
      return true;
    },
    startLogout() {
      loggingOut.current = true;
    },
    // pages loaded without any session go to /login instead
    dialog: expired && user.current !== null ? (
      <SessionExpiredDialog
        username={user.current ?? ""}
        onLoggedIn={() => {
          setExpired(false);
          qc.invalidateQueries();
        }}
      />
    ) : null,
  };
}

function SessionExpiredDialog({
  username,
  onLoggedIn,
}: {
  username: string;
  onLoggedIn: () => void;
}) {
  const [name, setName] = useState(username);
  const [password, setPassword] = useState("");

  const login = useMutation({
    mutationFn: () => authApi.login(name, password),
    onSuccess: onLoggedIn,
    onError: (e: unknown) => {
      const detail = (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      toast.error(detail ?? "Anmeldung fehlgeschlagen");
    },
  });

  return (
    <Dialog.Root open>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-black/50 z-[60]" />
        <Dialog.Content
          className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-[60] bg-white text-foreground rounded-xl shadow-xl w-80 p-6 space-y-4"
          onInteractOutside={(e) => e.preventDefault()}
          onEscapeKeyDown={(e) => e.preventDefault()}
        >
          <Dialog.Title className="font-semibold">Sitzung abgelaufen</Dialog.Title>
          <Dialog.Description className="text-sm text-muted-foreground">
            Bitte erneut anmelden. Ihre Eingaben bleiben erhalten; speichern Sie danach noch einmal.
          </Dialog.Description>
          <form
            className="space-y-3"
            onSubmit={(e) => {
              e.preventDefault();
              login.mutate();
            }}
          >
            <input
              aria-label="Benutzername"
              value={name}
              onChange={(e) => setName(e.target.value)}
              autoComplete="username"
              className="w-full border rounded-md px-3 py-2 text-sm"
            />
            <input
              aria-label="Passwort"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              className="w-full border rounded-md px-3 py-2 text-sm"
              autoFocus
            />
            <button
              type="submit"
              disabled={login.isPending || !name || !password}
              className="w-full bg-primary text-white rounded-md py-2 text-sm disabled:opacity-50"
            >
              {login.isPending ? "Bitte warten…" : "Anmelden"}
            </button>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
