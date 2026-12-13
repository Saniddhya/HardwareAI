"use client";

import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, RefreshCw, ShieldAlert } from "lucide-react";
import { AppHeader } from "@/components/app-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { StatusBadge } from "@/components/ui/status-badge";
import { hardwareApi } from "@/services/api";
import { formatDateTime } from "@/services/format";

export default function DiagnosticsPage() {
  const { data: caps, refetch: refetchCaps, isFetching } = useQuery({
    queryKey: ["capabilities"],
    queryFn: hardwareApi.getCapabilities,
  });

  const { data: details } = useQuery({
    queryKey: ["hardware-details"],
    queryFn: () => hardwareApi.getHardwareDetails(false),
  });

  const { data: scanHistory } = useQuery({
    queryKey: ["scan-history"],
    queryFn: hardwareApi.getScanHistory,
  });

  const availableUtils = caps?.utilities.filter((u) => u.available) || [];
  const missingUtils = caps?.utilities.filter((u) => !u.available) || [];

  const subsystemStatuses = details
    ? [
        { name: "CPU", status: details.cpu.overall_status },
        { name: "Memory Summary", status: details.memory_summary.overall_status },
        { name: "Memory Topology", status: details.memory_topology.overall_status },
        { name: "GPU", status: details.gpu.overall_status },
        { name: "Storage", status: details.storage.overall_status },
        { name: "Motherboard", status: details.motherboard.overall_status },
        { name: "BIOS", status: details.bios.overall_status },
        { name: "OS", status: details.os.overall_status },
      ].filter((s) => s.status !== "verified")
    : [];

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <AppHeader />

      <main className="mx-auto max-w-[1150px] space-y-6 px-4 py-10 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-[#0F172A]">Diagnostics</h1>
            <p className="mt-1 text-sm text-[#64748B]">
              Inspect available utilities, missing packages, privilege issues, unsupported fields, and scan logs.
            </p>
          </div>
          <Button variant="outline" onClick={() => refetchCaps()} disabled={isFetching}>
            <RefreshCw className={`h-4 w-4 ${isFetching ? "animate-spin" : ""}`} />
            <span>Re-check Utilities</span>
          </Button>
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          {/* Available Utilities */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                <h2 className="font-semibold text-[#0F172A]">
                  Available Utilities ({availableUtils.length})
                </h2>
              </div>
            </CardHeader>
            <CardContent className="space-y-2.5 text-sm">
              {availableUtils.length > 0 ? (
                availableUtils.map((u) => (
                  <div
                    key={u.name}
                    className="flex items-center justify-between rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3"
                  >
                    <div>
                      <p className="font-mono font-semibold text-[#0F172A]">{u.name}</p>
                      <p className="text-xs text-[#64748B]">{u.path}</p>
                    </div>
                    <StatusBadge status="verified" label="Ready" />
                  </div>
                ))
              ) : (
                <p className="text-xs text-[#64748B]">
                  No Linux inspection utilities detected on current host ({caps?.platform_system}).
                </p>
              )}
            </CardContent>
          </Card>

          {/* Missing Utilities */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-amber-600" />
                <h2 className="font-semibold text-[#0F172A]">
                  Missing Utilities ({missingUtils.length})
                </h2>
              </div>
            </CardHeader>
            <CardContent className="space-y-2.5 text-sm">
              {missingUtils.length > 0 ? (
                missingUtils.map((u) => (
                  <div
                    key={u.name}
                    className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-semibold text-[#0F172A]">{u.name}</span>
                      <StatusBadge status="unavailable" label="Missing" />
                    </div>
                    <p className="mt-1 text-xs text-[#64748B]">{u.notes}</p>
                  </div>
                ))
              ) : (
                <p className="text-xs text-emerald-700">All supported Linux utilities are installed.</p>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Permission Problems & Unsupported Information */}
        <div className="grid gap-6 md:grid-cols-2">
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-red-600" />
                <h2 className="font-semibold text-[#0F172A]">Permission &amp; Platform Issues</h2>
              </div>
            </CardHeader>
            <CardContent className="space-y-2 text-xs text-[#64748B]">
              <p>
                DMI Sysfs Readable: <strong>{caps?.dmi_sysfs_readable ? "Yes" : "No"}</strong> ·
                Procfs Readable: <strong>{caps?.procfs_readable ? "Yes" : "No"}</strong>
              </p>
              {caps && caps.permission_issues.length > 0 ? (
                <ul className="list-disc space-y-1.5 pl-5 text-amber-900">
                  {caps.permission_issues.map((issue, i) => (
                    <li key={i}>{issue}</li>
                  ))}
                </ul>
              ) : (
                <p className="text-emerald-700">No permission blocks detected.</p>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <h2 className="font-semibold text-[#0F172A]">
                Incomplete / Unsupported Subsystems
              </h2>
            </CardHeader>
            <CardContent className="space-y-2.5 text-sm">
              {subsystemStatuses.length > 0 ? (
                subsystemStatuses.map((s) => (
                  <div
                    key={s.name}
                    className="flex items-center justify-between rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3"
                  >
                    <span className="font-medium text-[#0F172A]">{s.name}</span>
                    <StatusBadge status={s.status} />
                  </div>
                ))
              ) : (
                <p className="text-xs text-emerald-700">
                  All hardware subsystems reported verified status.
                </p>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Scan History */}
        <Card>
          <CardHeader>
            <h2 className="font-semibold text-[#0F172A]">Hardware Scan History</h2>
          </CardHeader>
          <CardContent>
            {scanHistory && scanHistory.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[#E2E8F0] text-[#64748B]">
                      <th className="py-2 pr-4">Scan ID</th>
                      <th className="py-2 pr-4">Status</th>
                      <th className="py-2 pr-4">Progress</th>
                      <th className="py-2 pr-4">Started</th>
                      <th className="py-2">Completed</th>
                    </tr>
                  </thead>
                  <tbody>
                    {scanHistory.map((item) => (
                      <tr key={item.scan_id} className="border-b border-slate-100 last:border-none">
                        <td className="py-2.5 pr-4 font-mono text-[#0F172A]">{item.scan_id}</td>
                        <td className="py-2.5 pr-4">
                          <StatusBadge status={item.status} />
                        </td>
                        <td className="py-2.5 pr-4">{item.progress_percent}%</td>
                        <td className="py-2.5 pr-4 text-[#64748B]">
                          {formatDateTime(item.started_at)}
                        </td>
                        <td className="py-2.5 text-[#64748B]">
                          {formatDateTime(item.completed_at)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-sm text-[#64748B]">No hardware scans recorded yet.</p>
            )}
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
