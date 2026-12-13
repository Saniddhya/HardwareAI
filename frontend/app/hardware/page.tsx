"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { AppHeader } from "@/components/app-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { StatusBadge } from "@/components/ui/status-badge";
import { hardwareApi } from "@/services/api";
import { formatBytes, formatDateTime } from "@/services/format";
import type { HardwareField } from "@/types/hardware";

function FieldRow({
  label,
  field,
  isBytes = false,
}: {
  label: string;
  field: HardwareField<unknown>;
  isBytes?: boolean;
}) {
  const display =
    field.value === null || field.value === undefined
      ? "Unavailable"
      : isBytes && typeof field.value === "number"
      ? formatBytes(field.value)
      : typeof field.value === "boolean"
      ? field.value
        ? "Yes"
        : "No"
      : field.unit
      ? `${field.value} ${field.unit}`
      : String(field.value);

  return (
    <div className="flex flex-col gap-1 border-b border-[#E2E8F0] py-3 last:border-none sm:flex-row sm:items-center sm:justify-between">
      <div>
        <p className="text-sm font-medium text-[#0F172A]">{label}</p>
        <p className="text-xs text-[#64748B]">
          Source: <span className="font-mono">{field.source}</span>
          {field.error ? ` · ${field.error}` : ""}
        </p>
      </div>
      <div className="flex items-center gap-3">
        <span className="text-sm font-semibold text-[#0F172A]">{display}</span>
        <StatusBadge status={field.status} />
      </div>
    </div>
  );
}

export default function HardwareDetailsPage() {
  const queryClient = useQueryClient();
  const { data: details, isLoading } = useQuery({
    queryKey: ["hardware-details"],
    queryFn: () => hardwareApi.getHardwareDetails(false),
  });

  const refreshMutation = useMutation({
    mutationFn: () => hardwareApi.getHardwareDetails(true),
    onSuccess: (fresh) => {
      queryClient.setQueryData(["hardware-details"], fresh);
      queryClient.invalidateQueries({ queryKey: ["hardware-summary"] });
    },
  });

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <AppHeader />

      <main className="mx-auto max-w-[1150px] space-y-6 px-4 py-10 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-[#0F172A]">Hardware Details</h1>
            <p className="mt-1 text-sm text-[#64748B]">
              Full normalized hardware inventory with per-field source and verification provenance.
            </p>
          </div>
          <Button
            onClick={() => refreshMutation.mutate()}
            disabled={refreshMutation.isPending}
          >
            <RefreshCw
              className={`h-4 w-4 ${refreshMutation.isPending ? "animate-spin" : ""}`}
            />
            <span>Refresh Live Hardware</span>
          </Button>
        </div>

        {isLoading || !details ? (
          <Card>
            <CardContent className="py-10 text-center text-sm text-[#64748B]">
              Inspecting hardware details...
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-6">
            <p className="text-xs text-[#64748B]">
              Collected at: {formatDateTime(details.collected_at)}
              {details.cache_age_seconds !== null
                ? ` (Cached ${details.cache_age_seconds.toFixed(0)}s ago)`
                : " (Freshly scanned)"}
            </p>

            {/* CPU */}
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold text-[#0F172A]">Processor (CPU)</h2>
                  <StatusBadge status={details.cpu.overall_status} />
                </div>
              </CardHeader>
              <CardContent>
                <FieldRow label="Model" field={details.cpu.model} />
                <FieldRow label="Vendor" field={details.cpu.vendor} />
                <FieldRow label="Architecture" field={details.cpu.architecture} />
                <FieldRow label="Physical Cores" field={details.cpu.physical_cores} />
                <FieldRow label="Logical Cores" field={details.cpu.logical_cores} />
                <FieldRow label="Threads per Core" field={details.cpu.threads_per_core} />
                <FieldRow label="Max Frequency" field={details.cpu.max_frequency_mhz} />
                <FieldRow label="L2 Cache" field={details.cpu.cache_l2} />
                <FieldRow label="L3 Cache" field={details.cpu.cache_l3} />
              </CardContent>
            </Card>

            {/* RAM Summary & Topology */}
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold text-[#0F172A]">Memory (RAM &amp; Slots)</h2>
                  <StatusBadge status={details.memory_topology.overall_status} />
                </div>
              </CardHeader>
              <CardContent>
                <FieldRow label="Installed OS Total RAM" field={details.memory_summary.total_bytes} isBytes />
                <FieldRow label="Available Operating Memory" field={details.memory_summary.available_bytes} isBytes />
                <FieldRow label="Total Physical Slots" field={details.memory_topology.total_slots} />
                <FieldRow label="Occupied Slots" field={details.memory_topology.occupied_slots} />
                <FieldRow label="Available Empty Slots" field={details.memory_topology.available_slots} />
                <FieldRow label="Max Motherboard Capacity" field={details.memory_topology.max_capacity_bytes} isBytes />
                <FieldRow label="Upgradeable" field={details.memory_topology.upgradeable} />
                <FieldRow label="Upgrade Notes" field={details.memory_topology.upgrade_notes} />

                {details.memory_topology.modules.length > 0 && (
                  <div className="mt-4 grid gap-3 sm:grid-cols-2">
                    {details.memory_topology.modules.map((m, idx) => (
                      <div
                        key={idx}
                        className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3.5 text-xs space-y-1"
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-[#0F172A]">
                            {m.locator.value || `Slot ${idx + 1}`}
                          </span>
                          <StatusBadge
                            status={m.populated ? "verified" : "unavailable"}
                            label={m.populated ? "Populated" : "Empty"}
                          />
                        </div>
                        <p className="text-[#64748B]">
                          Capacity: {formatBytes(m.capacity_bytes.value)} · Type:{" "}
                          {m.memory_type.value || "Unknown"} · Speed:{" "}
                          {m.speed_mts.value ? `${m.speed_mts.value} MT/s` : "Unavailable"}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            {/* GPU */}
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold text-[#0F172A]">Graphics (GPU)</h2>
                  <StatusBadge status={details.gpu.overall_status} />
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                {details.gpu.devices.length > 0 ? (
                  details.gpu.devices.map((gpu) => (
                    <div
                      key={gpu.index}
                      className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4"
                    >
                      <FieldRow label={`GPU #${gpu.index} Model`} field={gpu.name} />
                      <FieldRow label="Vendor" field={gpu.vendor} />
                      <FieldRow label="Classification" field={gpu.classification} />
                      <FieldRow label="Dedicated VRAM" field={gpu.vram_total_mb} />
                      <FieldRow label="Kernel Driver" field={gpu.driver} />
                      <FieldRow label="Driver Version" field={gpu.driver_version} />
                    </div>
                  ))
                ) : (
                  <FieldRow label="Detected GPUs" field={details.gpu.total_gpus} />
                )}
              </CardContent>
            </Card>

            {/* Storage */}
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold text-[#0F172A]">Storage Drives</h2>
                  <StatusBadge status={details.storage.overall_status} />
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <FieldRow label="Total Physical Capacity" field={details.storage.total_capacity_bytes} isBytes />
                {details.storage.devices.map((drive, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4"
                  >
                    <FieldRow label="Device Path" field={drive.path} />
                    <FieldRow label="Model" field={drive.model} />
                    <FieldRow label="Type" field={drive.device_type} />
                    <FieldRow label="Interface" field={drive.interface} />
                    <FieldRow label="Capacity" field={drive.capacity_bytes} isBytes />
                    <FieldRow label="Filesystem(s)" field={drive.filesystem} />
                  </div>
                ))}
              </CardContent>
            </Card>

            {/* Motherboard, BIOS, OS */}
            <div className="grid gap-6 md:grid-cols-2">
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <h2 className="font-semibold text-[#0F172A]">Motherboard &amp; BIOS</h2>
                    <StatusBadge status={details.motherboard.overall_status} />
                  </div>
                </CardHeader>
                <CardContent>
                  <FieldRow label="Board Manufacturer" field={details.motherboard.manufacturer} />
                  <FieldRow label="Board Model" field={details.motherboard.product_name} />
                  <FieldRow label="Board Version" field={details.motherboard.version} />
                  <FieldRow label="BIOS Vendor" field={details.bios.vendor} />
                  <FieldRow label="BIOS Version" field={details.bios.version} />
                  <FieldRow label="BIOS Release Date" field={details.bios.release_date} />
                  <FieldRow label="UEFI Boot" field={details.bios.uefi_boot} />
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <h2 className="font-semibold text-[#0F172A]">Operating System</h2>
                    <StatusBadge status={details.os.overall_status} />
                  </div>
                </CardHeader>
                <CardContent>
                  <FieldRow label="Distribution" field={details.os.distro_name} />
                  <FieldRow label="Version" field={details.os.distro_version} />
                  <FieldRow label="Kernel Release" field={details.os.kernel_release} />
                  <FieldRow label="Architecture" field={details.os.architecture} />
                  <FieldRow label="Hostname" field={details.os.hostname} />
                  <FieldRow label="Uptime" field={details.os.uptime_seconds} />
                </CardContent>
              </Card>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
