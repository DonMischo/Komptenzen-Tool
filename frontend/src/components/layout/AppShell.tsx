"use client";

import { useEffect, useState } from "react";
import { useRouter, usePathname } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import api, { authApi, getActiveDb, setActiveDb } from "@/lib/api";
import { confirmDiscard } from "@/lib/unsaved";
import { useSessionExpiry } from "@/components/layout/SessionExpiredDialog";
import { QK } from "@/lib/queries";
import { cn } from "@/lib/utils";
import { AuthStatusResponse } from "@/types/api";
import { FaqModal } from "@/components/help/FaqModal";
import { ExportProgress } from "@/components/admin/ExportProgress";
import { useExportJobsContext } from "@/contexts/ExportJobsContext";
import {
  Settings,
  CheckSquare,
  Users,
  ClipboardList,
  ShieldCheck,
  LogOut,
  LayoutDashboard,
  HelpCircle,
  BookHeart,
} from "lucide-react";

const ADMIN_ONLY_PATHS = ["/setup", "/admin", "/overview"];

const ADMIN_NAV = [
  { href: "/setup",         label: "Setup",         icon: Settings },
  { href: "/kompetenzen",   label: "Kompetenzen",   icon: CheckSquare },
  { href: "/schuelerdaten", label: "Schülerdaten",  icon: Users },
  { href: "/stammdaten",    label: "Stammdaten",    icon: ClipboardList },
  { href: "/foerder",       label: "LB/GB",         icon: BookHeart },
  { href: "/overview",      label: "Übersicht",     icon: LayoutDashboard },
  { href: "/admin",         label: "Admin",         icon: ShieldCheck },
];

const LEHRER_NAV = [
  { href: "/kompetenzen",   label: "Kompetenzen",   icon: CheckSquare },
  { href: "/schuelerdaten", label: "Schülerdaten",  icon: Users },
  { href: "/stammdaten",    label: "Stammdaten",    icon: ClipboardList },
  { href: "/foerder",       label: "LB/GB",         icon: BookHeart },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const qc = useQueryClient();
  const [faqOpen, setFaqOpen] = useState(false);

  const { data: auth } = useQuery<AuthStatusResponse>({
    queryKey: QK.authStatus,
    queryFn: () => authApi.me().then((r) => r.data),
  });

  const isAdmin = auth?.role === "admin";
  const NAV = isAdmin ? ADMIN_NAV : LEHRER_NAV;

  const { jobs, cancelJob, dismissJob } = useExportJobsContext();

  // Teachers always work on the newest report database; admins keep the one
  // they selected in Setup.
  const [dbReady, setDbReady] = useState(false);
  useEffect(() => {
    // only once per page: after a re-login there may be unsaved input on screen
    if (!auth?.authenticated || dbReady) return;
    if (auth.role === "admin" && getActiveDb()) {
      setDbReady(true);
      return;
    }
    api.get("/public/latest-db")
      .then((res) => {
        const db = res.data?.db as string | null;
        if (db && db !== getActiveDb()) {
          setActiveDb(db);
          // nothing loaded from the previous database may stay on screen
          qc.resetQueries({ predicate: (q) => q.queryKey[0] !== "auth" });
        }
      })
      .catch(() => {})
      .finally(() => setDbReady(true));
  }, [auth?.authenticated, auth?.role, dbReady, qc]);

  const session = useSessionExpiry(auth);

  useEffect(() => {
    if (!auth) return;
    if (!auth.authenticated) {
      if (!session.keepPage()) router.replace("/login");
      return;
    }
    // Redirect lehrer away from admin-only pages
    if (!isAdmin && ADMIN_ONLY_PATHS.some((p) => pathname.startsWith(p))) {
      router.replace("/kompetenzen");
    }
  }, [auth, isAdmin, pathname, router]); // eslint-disable-line react-hooks/exhaustive-deps

  const logout = useMutation({
    mutationFn: () => {
      session.startLogout();
      return authApi.logout();
    },
    onSuccess: () => {
      qc.clear();
      router.replace("/login");
    },
  });

  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside className="w-56 bg-slate-900 text-slate-100 flex flex-col shrink-0 h-screen sticky top-0">
        <div className="px-4 py-5 border-b border-slate-700 shrink-0">
          <h1 className="font-bold text-base leading-tight">Kompetenzen-Tool</h1>
        </div>

        <nav className="flex-1 min-h-0 py-4 space-y-1 px-2 overflow-y-auto">
          {NAV.map(({ href, label, icon: Icon }) => (
            <button
              key={href}
              onClick={() => { if (href !== pathname && confirmDiscard()) router.push(href); }}
              className={cn(
                "w-full flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors text-left",
                pathname === href
                  ? "bg-slate-700 text-white"
                  : "text-slate-300 hover:bg-slate-800 hover:text-white"
              )}
            >
              <Icon className="h-4 w-4 shrink-0" />
              {label}
            </button>
          ))}
        </nav>

        <div className="px-2 pb-4 border-t border-slate-700 pt-3 space-y-1">
          {/* FAQ */}
          <button
            onClick={() => setFaqOpen(true)}
            className="w-full flex items-center gap-3 px-3 py-2 rounded-md text-sm text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
          >
            <HelpCircle className="h-4 w-4" />
            Hilfe &amp; FAQ
          </button>
          <button
            onClick={() => { if (confirmDiscard()) logout.mutate(); }}
            className="w-full flex items-center gap-3 px-3 py-2 rounded-md text-sm text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
          >
            <LogOut className="h-4 w-4" />
            Abmelden
          </button>
        </div>
        <FaqModal open={faqOpen} onClose={() => setFaqOpen(false)} />
      </aside>

      {session.dialog}

      {/* Main content */}
      <main className="flex-1 overflow-auto bg-muted/20">
        <div className="max-w-6xl mx-auto p-6">
          {dbReady ? (
            children
          ) : (
            <div className="flex items-center justify-center min-h-[50vh]">
              <div className="animate-pulse text-muted-foreground">Laden…</div>
            </div>
          )}
        </div>
      </main>

      {/* Export jobs sidebar — admin only, persists across all pages */}
      {isAdmin && jobs.length > 0 && (
        <aside className="w-72 shrink-0 border-l bg-muted/10 h-screen sticky top-0 overflow-y-auto">
          <div className="p-4 space-y-3">
            <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wide">Exporte</h2>
            {jobs.map((job) => (
              <ExportProgress
                key={job.id}
                label={job.label}
                events={job.events}
                total={job.total}
                isDone={job.isDone}
                onStop={() => cancelJob(job.id)}
                onClose={() => dismissJob(job.id)}
              />
            ))}
          </div>
        </aside>
      )}
    </div>
  );
}
