import { cn } from "@/lib/utils";

/** Sidebar entry as in the Werkstatt-Tool: orange when selected, beige on hover. */
export function sidebarItem(active = false, muted = false) {
  return cn(
    "w-full h-10 flex items-center gap-3 px-3 rounded-lg text-sm transition-colors text-left shrink-0",
    active
      ? "bg-[var(--sidebar-active)] text-white"
      : cn("hover:bg-[var(--sidebar-hover)]", muted && "text-[var(--sidebar-muted)]")
  );
}
