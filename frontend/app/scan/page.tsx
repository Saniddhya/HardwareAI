"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Loader2,
  Play,
  RotateCcw,
} from "lucide-react";
import { AppHeader } from "@/components/app-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { StatusBadge } from "@/components/ui/status-badge";
import { hardwareApi } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";

export default function HardwareScanPage() {
  const queryClient = useQueryClient();
  const { activeScanId, setActiveScanId } = useAppStore();
  const [scanId, setScanId] = useState<string | null>(activeScanId);

  const startMutation = useMutation({
    mutationFn: (categories?: string[]) => hardwareApi.startScan(true, categories),
    onSuccess: (res) => {
      setScanId(res.scan_id);
      setActiveScanId(res.scan_id);
    },
  });

  const { data: scan, isError, error } = useQuery({
    queryKey: ["scan-status", scanId],
    queryFn: () => hardwareApi.getScanStatus(scanId as string),
    enabled: Boolean(scanId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (status === "pending" || status === "running") {
        return 400;
      }
      return false;
    },
  });

  useEffect(() => {
    if (scan && (scan.status === "completed" || scan.status === "partial")) {
      queryClient.invalidateQueries({ queryKey: ["hardware-summary"] });
      queryClient.invalidateQueries({ queryKey: ["hardware-details"] });
      queryClient.invalidateQueries({ queryKey: ["agent-status"] });
    }
  }, [scan, queryClient]);

  const failedCategories =
    scan?.categories
      .filter((c) => c.status === "failed" || c.status === "partial")
      .map((c) => c.category) || [];

  const isRunning = scan?.status === "pending" || scan?.status === "running";

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <AppHeader />

      <main className="mx-auto max-w-[1000px] space-y-6 px-4 py-10 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-[#0F172A]">Hardware Scanning</h1>
            <p className="mt-1 text-sm text-[#64748B]">
              Execute live Linux hardware detection and track real-time backend progress per subsystem.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <Button
              onClick={() => startMutation.mutate(undefined)}
              disabled={startMutation.isPending || isRunning}
            >
              {isRunning ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Play className="h-4 w-4" />
              )}
              <span>{scanId ? "Run Full Rescan" : "Start Hardware Scan"}</span>
            </Button>

            {failedCategories.length > 0 && !isRunning && (
              <Button
                variant="outline"
                onClick={() => startMutation.mutate(failedCategories)}
              >
                <RotateCcw className="h-4 w-4" />
                <span>Retry Incomplete ({failedCategories.length})</span>
              </Button>
            )}
          </div>
        </div>

        {isError && (
          <Card className="border-red-200 bg-red-50">
            <CardContent className="flex items-center gap-3 text-sm text-red-800">
              <AlertTriangle className="h-5 w-5 shrink-0" />
              <span>{(error as Error)?.message || "Failed to poll hardware scan."}</span>
            </CardContent>
          </Card>
        )}

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <h2 className="font-semibold text-[#0F172A]">Scan Progress</h2>
                <p className="text-xs text-[#64748B]">
                  {scan
                    ? `Scan ID: ${scan.scan_id}`
                    : "Click 'Start Hardware Scan' to inspect local hardware."}
                </p>
              </div>
              {scan && <StatusBadge status={scan.status} />}
            </div>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Real Progress Bar */}
            <div>
              <div className="mb-2 flex items-center justify-between text-sm">
                <span className="font-medium text-[#0F172A]">Completion</span>
                <span className="font-semibold text-[#2563EB]">
                  {scan ? `${scan.progress_percent}%` : "0%"}
                </span>
              </div>
              <div className="h-3 w-full overflow-hidden rounded-full bg-[#E2E8F0]">
                <div
                  className="h-full rounded-full bg-[#2563EB] transition-all duration-300"
                  style={{ width: `${scan?.progress_percent || 0}%` }}
                />
              </div>
            </div>

            {/* Category Steps */}
            {scan ? (
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {scan.categories.map((cat) => (
                  <div
                    key={cat.category}
                    className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-medium text-[#0F172A]">{cat.label}</span>
                      <StatusBadge status={cat.status} />
                    </div>
                    <p className="mt-2 text-xs text-[#64748B]">
                      {cat.message || "Waiting for backend worker..."}
                    </p>
                  </div>
                ))}
              </div>
            ) : (
              <div className="rounded-xl border border-dashed border-[#E2E8F0] p-8 text-center text-sm text-[#64748B]">
                No active scan yet. HardwareAI inspects CPU, RAM summary, RAM DIMM topology,
                GPU, storage, motherboard, BIOS, OS, and system utility capabilities.
              </div>
            )}

            {scan && !isRunning && (
              <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[#E2E8F0] bg-[#FFFFFF] p-4">
                <div className="flex items-center gap-2.5 text-sm">
                  <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                  <span className="font-medium text-[#0F172A]">
                    Hardware scan finished ({scan.status}).
                  </span>
                </div>
                <div className="flex items-center gap-3">
                  <Link
                    href="/hardware"
                    className="inline-flex h-9 items-center rounded-[10px] border border-[#E2E8F0] px-4 text-sm font-medium text-[#0F172A] hover:bg-[#F8FAFC]"
                  >
                    Inspect Details
                  </Link>
                  <Link
                    href="/dashboard"
                    className="inline-flex h-9 items-center gap-2 rounded-[10px] bg-[#2563EB] px-4 text-sm font-semibold text-white hover:bg-[#1D4ED8]"
                  >
                    <span>Ask HardwareAI</span>
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
