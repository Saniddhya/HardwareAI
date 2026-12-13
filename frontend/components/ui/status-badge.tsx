import { cn } from "@/services/format";
import type { FieldStatus } from "@/types/hardware";

export function StatusBadge({
  status,
  label,
}: {
  status: FieldStatus | string;
  label?: string;
}) {
  const styles: Record<string, string> = {
    verified: "bg-emerald-50 text-emerald-700 border-emerald-200",
    completed: "bg-emerald-50 text-emerald-700 border-emerald-200",
    success: "bg-emerald-50 text-emerald-700 border-emerald-200",
    ok: "bg-emerald-50 text-emerald-700 border-emerald-200",
    partial: "bg-amber-50 text-amber-700 border-amber-200",
    running: "bg-blue-50 text-[#2563EB] border-blue-200",
    pending: "bg-slate-100 text-[#64748B] border-[#E2E8F0]",
    unavailable: "bg-slate-100 text-[#64748B] border-[#E2E8F0]",
    unsupported: "bg-orange-50 text-orange-700 border-orange-200",
    permission_denied: "bg-red-50 text-red-700 border-red-200",
    denied: "bg-red-50 text-red-700 border-red-200",
    failed: "bg-red-50 text-red-700 border-red-200",
    error: "bg-red-50 text-red-700 border-red-200",
  };

  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize",
        styles[status] || "bg-slate-100 text-[#64748B] border-[#E2E8F0]"
      )}
    >
      {label || status.replace(/_/g, " ")}
    </span>
  );
}
