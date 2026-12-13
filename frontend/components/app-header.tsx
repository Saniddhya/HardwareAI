"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Cpu, ShieldCheck, WifiOff, AlertTriangle } from "lucide-react";
import { hardwareApi } from "@/services/api";
import { cn } from "@/services/format";

const NAV_LINKS = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/hardware", label: "Hardware Details" },
  { href: "/diagnostics", label: "Diagnostics" },
  { href: "/scan", label: "Scan" },
  { href: "/connect", label: "Agent" },
  { href: "/settings", label: "Settings" },
];

export function AppHeader() {
  const pathname = usePathname();
  const { data: health, isError } = useQuery({
    queryKey: ["health"],
    queryFn: hardwareApi.getHealth,
    refetchInterval: 15000,
  });

  return (
    <header className="sticky top-0 z-30 border-b border-[#E2E8F0] bg-[#FFFFFF]/95 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-[1440px] items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-6">
          <Link href="/" className="flex items-center gap-2.5 font-semibold text-[#0F172A]">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#2563EB] text-white">
              <Cpu className="h-5 w-5" />
            </span>
            <span className="text-base tracking-tight">HardwareAI</span>
          </Link>

          <nav className="hidden md:flex items-center gap-1">
            {NAV_LINKS.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "rounded-[10px] px-3 py-1.5 text-sm font-medium transition-colors",
                    active
                      ? "bg-[#EFF6FF] text-[#2563EB]"
                      : "text-[#64748B] hover:bg-[#F8FAFC] hover:text-[#0F172A]"
                  )}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-2.5">
          <span
            title="All processing runs locally without cloud APIs"
            className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700"
          >
            <WifiOff className="h-3.5 w-3.5" />
            <span>Offline-First Local</span>
          </span>

          {isError ? (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-red-200 bg-red-50 px-3 py-1 text-xs font-medium text-red-700">
              <AlertTriangle className="h-3.5 w-3.5" />
              <span>Backend Offline</span>
            </span>
          ) : health ? (
            <span
              className={cn(
                "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium",
                health.configured_model_available
                  ? "border-blue-200 bg-blue-50 text-[#2563EB]"
                  : "border-amber-200 bg-amber-50 text-amber-700"
              )}
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              <span>
                {health.configured_model_available
                  ? `LLM Ready (${health.configured_model})`
                  : "Local LLM Unavailable"}
              </span>
            </span>
          ) : null}
        </div>
      </div>
    </header>
  );
}
