"use client";

import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Cpu,
  Link2,
  RefreshCw,
  ShieldAlert,
} from "lucide-react";
import { AppHeader } from "@/components/app-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { StatusBadge } from "@/components/ui/status-badge";
import { hardwareApi } from "@/services/api";
import { formatDateTime } from "@/services/format";
import { useAppStore } from "@/store/useAppStore";

export default function ConnectPage() {
  const queryClient = useQueryClient();
  const setPairingInfo = useAppStore((s) => s.setPairingInfo);

  const {
    data: status,
    isLoading,
    isError,
    error,
    refetch,
    isFetching,
  } = useQuery({
    queryKey: ["agent-status"],
    queryFn: hardwareApi.getAgentStatus,
  });

  const pairMutation = useMutation({
    mutationFn: () => hardwareApi.pairAgent("HardwareAI Web Console"),
    onSuccess: (res) => {
      setPairingInfo(res.device_id, res.pairing_token);
      queryClient.invalidateQueries({ queryKey: ["agent-status"] });
    },
  });

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <AppHeader />

      <main className="mx-auto max-w-[1100px] space-y-6 px-4 py-10 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-[#0F172A]">Local Agent Connection</h1>
            <p className="mt-1 text-sm text-[#64748B]">
              Verify backend health, local Ollama model readiness, Linux utilities, and device pairing.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <Button variant="outline" onClick={() => refetch()} disabled={isFetching}>
              <RefreshCw className={`h-4 w-4 ${isFetching ? "animate-spin" : ""}`} />
              <span>Retry Verification</span>
            </Button>
            <Link
              href="/scan"
              className="inline-flex h-10 items-center gap-2 rounded-[12px] bg-[#2563EB] px-5 text-sm font-semibold text-white hover:bg-[#1D4ED8]"
            >
              <span>Run Hardware Scan</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>

        {isError ? (
          <Card className="border-red-200 bg-red-50">
            <CardContent className="flex items-start gap-3 text-red-800">
              <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" />
              <div>
                <h2 className="font-semibold">Local Backend Unreachable</h2>
                <p className="mt-1 text-sm">
                  {(error as Error)?.message || "Could not connect to FastAPI at http://127.0.0.1:8000."}
                </p>
                <Button
                  size="sm"
                  variant="danger"
                  className="mt-3"
                  onClick={() => refetch()}
                >
                  Retry Connection
                </Button>
              </div>
            </CardContent>
          </Card>
        ) : isLoading || !status ? (
          <Card>
            <CardContent className="py-10 text-center text-sm text-[#64748B]">
              Verifying local agent and Ollama status...
            </CardContent>
          </Card>
        ) : (
          <>
            {/* Top Status Cards */}
            <div className="grid gap-4 md:grid-cols-4">
              <Card>
                <CardContent className="space-y-1.5">
                  <span className="text-xs font-medium text-[#64748B]">Agent Status</span>
                  <div className="flex items-center justify-between">
                    <span className="text-base font-semibold text-[#0F172A]">
                      {status.agent_connected ? "Connected" : "Offline"}
                    </span>
                    <StatusBadge status={status.agent_connected ? "verified" : "failed"} />
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="space-y-1.5">
                  <span className="text-xs font-medium text-[#64748B]">Device Identity</span>
                  <p className="truncate text-sm font-semibold text-[#0F172A]">
                    {status.hostname}
                  </p>
                  <p className="truncate font-mono text-xs text-[#64748B]">
                    {status.device_id || "Unassigned"}
                  </p>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="space-y-1.5">
                  <span className="text-xs font-medium text-[#64748B]">Local LLM (Ollama)</span>
                  <div className="flex items-center justify-between">
                    <span className="truncate text-sm font-semibold text-[#0F172A]">
                      {status.configured_model}
                    </span>
                    <StatusBadge
                      status={status.llm_available ? "verified" : "failed"}
                      label={status.llm_available ? "Ready" : "Unavailable"}
                    />
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="space-y-1.5">
                  <span className="text-xs font-medium text-[#64748B]">Host Platform</span>
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold text-[#0F172A]">
                      {status.platform_system}
                    </span>
                    <StatusBadge
                      status={status.os_supported ? "verified" : "unsupported"}
                      label={status.os_supported ? "Linux OK" : "Limited"}
                    />
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Pairing & LLM Errors */}
            <div className="grid gap-6 md:grid-cols-2">
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Link2 className="h-4 w-4 text-[#2563EB]" />
                      <h2 className="font-semibold text-[#0F172A]">Local Device Pairing</h2>
                    </div>
                    <StatusBadge
                      status={status.paired ? "verified" : "pending"}
                      label={status.paired ? "Paired" : "Not Paired"}
                    />
                  </div>
                </CardHeader>
                <CardContent className="space-y-4 text-sm text-[#64748B]">
                  <p>
                    Pair this browser session with your local HardwareAI backend instance.
                    Last hardware scan: <strong>{formatDateTime(status.last_scan_at)}</strong>.
                  </p>
                  <Button
                    onClick={() => pairMutation.mutate()}
                    disabled={pairMutation.isPending}
                  >
                    {pairMutation.isPending
                      ? "Pairing..."
                      : status.paired
                      ? "Re-verify & Rotate Local Token"
                      : "Pair Local Agent"}
                  </Button>
                  {pairMutation.isSuccess && (
                    <p className="text-xs text-emerald-700">
                      Paired device {pairMutation.data.device_id} at{" "}
                      {formatDateTime(pairMutation.data.paired_at)}.
                    </p>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <div className="flex items-center gap-2">
                    <Cpu className="h-4 w-4 text-[#2563EB]" />
                    <h2 className="font-semibold text-[#0F172A]">Local LLM Verification</h2>
                  </div>
                </CardHeader>
                <CardContent className="space-y-3 text-sm">
                  {status.llm_available ? (
                    <div className="flex items-start gap-2.5 text-emerald-700">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                      <div>
                        <p className="font-medium">
                          Model `{status.configured_model}` is verified locally in Ollama.
                        </p>
                        <p className="mt-1 text-xs text-[#64748B]">
                          Installed models: {status.available_models.join(", ") || "none"}
                        </p>
                      </div>
                    </div>
                  ) : (
                    <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-amber-900">
                      <p className="font-semibold">Local LLM Unavailable</p>
                      <p className="mt-1 text-xs">{status.llm_error}</p>
                      <p className="mt-2 font-mono text-xs">
                        Run locally: ollama serve &amp;&amp; ollama pull {status.configured_model}
                      </p>
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>

            {/* Utilities & Permissions */}
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold text-[#0F172A]">
                    System Utilities &amp; Permission Status
                  </h2>
                  <span className="text-xs text-[#64748B]">
                    Running as root: {status.capabilities.root_privileges ? "Yes" : "No (Unprivileged)"}
                  </span>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {status.capabilities.utilities.map((util) => (
                    <div
                      key={util.name}
                      className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3.5"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-sm font-semibold text-[#0F172A]">
                          {util.name}
                        </span>
                        <StatusBadge
                          status={util.available ? "verified" : "unavailable"}
                          label={util.available ? "Installed" : "Missing"}
                        />
                      </div>
                      <p className="mt-1.5 text-xs text-[#64748B]">{util.notes}</p>
                    </div>
                  ))}
                </div>

                {status.capabilities.permission_issues.length > 0 && (
                  <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
                    <div className="flex items-center gap-2 font-semibold">
                      <ShieldAlert className="h-4 w-4" />
                      <span>Permission &amp; Platform Notes</span>
                    </div>
                    <ul className="mt-2 list-disc space-y-1 pl-5">
                      {status.capabilities.permission_issues.map((issue) => (
                        <li key={issue}>{issue}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </CardContent>
            </Card>
          </>
        )}
      </main>
    </div>
  );
}
