"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  CheckCircle2,
  Circle,
  Lock,
  Server,
  Terminal,
} from "lucide-react";
import { AppHeader } from "@/components/app-header";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { StatusBadge } from "@/components/ui/status-badge";
import { hardwareApi } from "@/services/api";

export default function OnboardingPage() {
  const { data: status, isLoading } = useQuery({
    queryKey: ["agent-status"],
    queryFn: hardwareApi.getAgentStatus,
  });

  const checks = [
    {
      label: "Local FastAPI Backend Running",
      done: Boolean(status?.backend_healthy),
    },
    {
      label: "Local Ollama Model Available",
      done: Boolean(status?.llm_available),
    },
    {
      label: "Local Agent Paired",
      done: Boolean(status?.paired),
    },
    {
      label: "Initial Hardware Scan Completed",
      done: Boolean(status?.last_scan_at),
    },
  ];

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <AppHeader />

      <main className="mx-auto max-w-[1000px] space-y-6 px-4 py-10 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-[#0F172A]">
              HardwareAI Local Setup &amp; Onboarding
            </h1>
            <p className="mt-1 text-sm text-[#64748B]">
              Prepare your Linux environment for offline hardware inspection and local AI reasoning.
            </p>
          </div>
          <Link
            href="/connect"
            className="inline-flex h-10 items-center gap-2 rounded-[12px] bg-[#2563EB] px-5 text-sm font-semibold text-white hover:bg-[#1D4ED8]"
          >
            <span>Verify Agent Connection</span>
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        {/* Live Setup Progress */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-[#0F172A]">Setup Progress</h2>
              {isLoading ? (
                <StatusBadge status="pending" label="Checking..." />
              ) : (
                <StatusBadge
                  status={checks.every((c) => c.done) ? "verified" : "partial"}
                  label={`${checks.filter((c) => c.done).length}/${checks.length} Ready`}
                />
              )}
            </div>
          </CardHeader>
          <CardContent className="grid gap-3 sm:grid-cols-2">
            {checks.map((item) => (
              <div
                key={item.label}
                className="flex items-center gap-3 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3.5"
              >
                {item.done ? (
                  <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-600" />
                ) : (
                  <Circle className="h-5 w-5 shrink-0 text-[#64748B]" />
                )}
                <span className="text-sm font-medium text-[#0F172A]">{item.label}</span>
              </div>
            ))}
          </CardContent>
        </Card>

        <div className="grid gap-6 md:grid-cols-2">
          {/* Local Agent Explanation */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Server className="h-4 w-4 text-[#2563EB]" />
                <h2 className="font-semibold text-[#0F172A]">How the Local Agent Works</h2>
              </div>
            </CardHeader>
            <CardContent className="space-y-3 text-sm text-[#64748B]">
              <p>
                HardwareAI runs as a local unprivileged service on your Linux laptop. It exposes
                10 read-only inspection tools backed by standard system utilities (`lscpu`,
                `lsblk`, `lspci`, `free`, `dmidecode`, `nvidia-smi`, `/proc`, `/sys`).
              </p>
              <p>
                Every command runs with `shell=False`, fixed argument arrays, strict timeouts,
                and zero filesystem writes.
              </p>
            </CardContent>
          </Card>

          {/* System Requirements */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Terminal className="h-4 w-4 text-[#2563EB]" />
                <h2 className="font-semibold text-[#0F172A]">System Requirements</h2>
              </div>
            </CardHeader>
            <CardContent className="space-y-2 text-sm text-[#64748B]">
              <ul className="list-disc space-y-1.5 pl-5">
                <li>Linux OS (Ubuntu, Debian, Fedora, Arch, etc.)</li>
                <li>Python 3.11+ &amp; Node.js 18+</li>
                <li>Local Ollama with `qwen2.5:7b-instruct` (or compatible instruction model)</li>
                <li>Utilities: `util-linux` (`lscpu`, `lsblk`), `pciutils` (`lspci`), `dmidecode`</li>
                <li>Optional: scoped `sudoers` rule for non-root `dmidecode -t 16,17`</li>
              </ul>
            </CardContent>
          </Card>
        </div>

        {/* Installation & Privacy */}
        <Card>
          <CardHeader>
            <h2 className="font-semibold text-[#0F172A]">Offline Installation &amp; Startup</h2>
          </CardHeader>
          <CardContent className="space-y-4 text-sm text-[#64748B]">
            <pre className="overflow-x-auto rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4 font-mono text-xs text-[#0F172A]">
{`# 1. Verify environment & install local dependencies
./scripts/install.sh

# 2. Validate offline readiness (no external APIs, local Ollama model present)
./scripts/offline_check.sh

# 3. Launch FastAPI + Next.js locally
./scripts/start.sh`}
            </pre>

            <div className="flex items-start gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-emerald-900">
              <Lock className="mt-0.5 h-4 w-4 shrink-0" />
              <p className="text-xs leading-relaxed">
                <strong>Privacy Guarantee:</strong> HardwareAI blocks non-loopback LLM URLs
                when strict offline mode is enabled. All conversations and hardware snapshots
                are stored strictly in your local SQLite database.
              </p>
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
