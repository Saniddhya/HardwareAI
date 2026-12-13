import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

import LandingPage from "@/app/page";
import OnboardingPage from "@/app/onboarding/page";
import ConnectPage from "@/app/connect/page";
import HardwareScanPage from "@/app/scan/page";
import DashboardPage from "@/app/dashboard/page";
import HardwareDetailsPage from "@/app/hardware/page";
import { ApiError, hardwareApi } from "@/services/api";

vi.mock("next/navigation", () => ({
  usePathname: () => "/dashboard",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

const makeField = <T,>(value: T | null, status: "verified" | "unavailable" = "verified") => ({
  value,
  unit: null,
  source: "test-mock",
  status,
  collected_at: "2026-12-13T00:00:00Z",
  error: status === "unavailable" ? "Not available" : null,
});

const mockOverview = {
  os: {
    distro_name: makeField("Ubuntu 24.04 LTS"),
    distro_version: makeField("24.04"),
    distro_id: makeField("ubuntu"),
    kernel_release: makeField("6.8.0-generic"),
    kernel_version: makeField("#1 SMP"),
    architecture: makeField("x86_64"),
    hostname: makeField("thinkpad-dev"),
    uptime_seconds: makeField(1200),
    platform_system: makeField("Linux"),
    collected_at: "2026-12-13T00:00:00Z",
    overall_status: "verified" as const,
  },
  cpu: {
    model: makeField("AMD Ryzen 7 7840HS"),
    vendor: makeField("AuthenticAMD"),
    architecture: makeField("x86_64"),
    physical_cores: makeField(8),
    logical_cores: makeField(16),
    threads_per_core: makeField(2),
    sockets: makeField(1),
    base_frequency_mhz: makeField(3800),
    max_frequency_mhz: makeField(5100),
    current_frequency_mhz: makeField(4000),
    cache_l1d: makeField("256 KiB"),
    cache_l1i: makeField("256 KiB"),
    cache_l2: makeField("8 MiB"),
    cache_l3: makeField("16 MiB"),
    virtualization: makeField("AMD-V"),
    collected_at: "2026-12-13T00:00:00Z",
    overall_status: "verified" as const,
  },
  memory_summary: {
    total_bytes: makeField(17179869184),
    available_bytes: makeField(9663676416),
    used_bytes: makeField(7516192768),
    free_bytes: makeField(4294967296),
    cached_bytes: makeField(3221225472),
    swap_total_bytes: makeField(2147483648),
    swap_used_bytes: makeField(0),
    collected_at: "2026-12-13T00:00:00Z",
    overall_status: "verified" as const,
  },
  memory_topology: {
    total_slots: makeField(2),
    occupied_slots: makeField(1),
    available_slots: makeField(1),
    max_capacity_bytes: makeField(68719476736),
    upgradeable: makeField(true),
    upgrade_notes: makeField("1 unoccupied physical slot(s) detected."),
    modules: [],
    collected_at: "2026-12-13T00:00:00Z",
    overall_status: "verified" as const,
  },
  gpu: {
    devices: [
      {
        index: 0,
        name: makeField("Radeon 780M"),
        vendor: makeField("AMD"),
        pci_slot: makeField("c4:00.0"),
        pci_id: makeField("1002:15bf"),
        classification: makeField<"integrated">("integrated"),
        vram_total_mb: makeField<number>(null, "unavailable"),
        driver: makeField("amdgpu"),
        driver_version: makeField<string>(null, "unavailable"),
        temperature_c: makeField<number>(null, "unavailable"),
      },
    ],
    total_gpus: makeField(1),
    collected_at: "2026-12-13T00:00:00Z",
    overall_status: "verified" as const,
  },
  storage: {
    devices: [],
    total_capacity_bytes: makeField(1000204886016),
    device_count: makeField(1),
    collected_at: "2026-12-13T00:00:00Z",
    overall_status: "verified" as const,
  },
  motherboard: {
    manufacturer: makeField("LENOVO"),
    product_name: makeField("21J8"),
    version: makeField("SDK0"),
    chassis_type: makeField("Notebook"),
    system_vendor: makeField("LENOVO"),
    system_product: makeField("IdeaPad Pro"),
    collected_at: "2026-12-13T00:00:00Z",
    overall_status: "verified" as const,
  },
  bios: {
    vendor: makeField("LENOVO"),
    version: makeField("MACN26WW"),
    release_date: makeField("05/12/2024"),
    uefi_boot: makeField(true),
    collected_at: "2026-12-13T00:00:00Z",
    overall_status: "verified" as const,
  },
  capabilities: {
    os_supported: true,
    platform_system: "Linux",
    root_privileges: false,
    dmi_sysfs_readable: true,
    procfs_readable: true,
    utilities: [],
    missing_utilities: [],
    permission_issues: [],
    collected_at: "2026-12-13T00:00:00Z",
  },
  collected_at: "2026-12-13T00:00:00Z",
  is_stale: false,
  cache_age_seconds: null,
};

describe("HardwareAI Frontend Screens", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(hardwareApi, "getHealth").mockResolvedValue({
      status: "ok",
      app_name: "HardwareAI",
      version: "1.0.0",
      offline_strict: true,
      database_ok: true,
      ollama_reachable: true,
      configured_model: "qwen2.5:7b-instruct",
      configured_model_available: true,
      timestamp: "2026-12-13T00:00:00Z",
    });
  });

  it("renders landing page with navigation and offline indicator", async () => {
    renderWithQuery(<LandingPage />);
    expect(screen.getByText(/Linux laptop hardware/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Get Started/i })).toHaveAttribute(
      "href",
      "/onboarding"
    );
    expect(screen.getByText(/Offline-First Local/i)).toBeInTheDocument();
  });

  it("renders onboarding checklist from live agent status", async () => {
    vi.spyOn(hardwareApi, "getAgentStatus").mockResolvedValue({
      agent_connected: true,
      paired: true,
      device_id: "hwai-1234",
      hostname: "thinkpad-dev",
      platform_system: "Linux",
      os_supported: true,
      backend_healthy: true,
      llm_available: false,
      llm_error: "Model missing",
      configured_model: "qwen2.5:7b-instruct",
      available_models: [],
      capabilities: mockOverview.capabilities,
      last_scan_at: null,
    });

    renderWithQuery(<OnboardingPage />);
    await waitFor(() => {
      expect(screen.getByText(/2\/4 Ready/i)).toBeInTheDocument();
    });
  });

  it("displays agent connection error and retry on backend failure", async () => {
    vi.spyOn(hardwareApi, "getAgentStatus").mockRejectedValue(
      new Error("ECONNREFUSED")
    );
    renderWithQuery(<ConnectPage />);
    await waitFor(() => {
      expect(screen.getByText(/Local Backend Unreachable/i)).toBeInTheDocument();
      expect(screen.getByText(/ECONNREFUSED/i)).toBeInTheDocument();
    });
  });

  it("runs hardware scan and displays real backend step progress", async () => {
    vi.spyOn(hardwareApi, "startScan").mockResolvedValue({
      scan_id: "scan-1",
      status: "completed",
      progress_percent: 100,
      categories: [
        {
          category: "cpu",
          label: "CPU & Cache",
          status: "completed",
          message: "Verified",
          updated_at: "2026-12-13T00:00:00Z",
        },
      ],
      started_at: "2026-12-13T00:00:00Z",
      completed_at: "2026-12-13T00:00:01Z",
      error: null,
      overview: null,
    });
    vi.spyOn(hardwareApi, "getScanStatus").mockResolvedValue({
      scan_id: "scan-1",
      status: "completed",
      progress_percent: 100,
      categories: [
        {
          category: "cpu",
          label: "CPU & Cache",
          status: "completed",
          message: "Verified",
          updated_at: "2026-12-13T00:00:00Z",
        },
      ],
      started_at: "2026-12-13T00:00:00Z",
      completed_at: "2026-12-13T00:00:01Z",
      error: null,
      overview: null,
    });

    renderWithQuery(<HardwareScanPage />);
    fireEvent.click(screen.getByRole("button", { name: /Start Hardware Scan/i }));
    await waitFor(() => {
      expect(screen.getByText("100%")).toBeInTheDocument();
      expect(screen.getByText("CPU & Cache")).toBeInTheDocument();
    });
  });

  it("renders dashboard hardware cards, handles chat input, and shows API errors", async () => {
    vi.spyOn(hardwareApi, "getHardwareSummary").mockResolvedValue({
      overview: mockOverview,
      last_scan_at: "2026-12-13T00:00:00Z",
    });
    vi.spyOn(hardwareApi, "getAgentStatus").mockResolvedValue({
      agent_connected: true,
      paired: true,
      device_id: "hwai-1234",
      hostname: "thinkpad-dev",
      platform_system: "Linux",
      os_supported: true,
      backend_healthy: true,
      llm_available: true,
      llm_error: null,
      configured_model: "qwen2.5:7b-instruct",
      available_models: ["qwen2.5:7b-instruct"],
      capabilities: mockOverview.capabilities,
      last_scan_at: "2026-12-13T00:00:00Z",
    });
    vi.spyOn(hardwareApi, "listConversations").mockResolvedValue([]);
    vi.spyOn(hardwareApi, "sendChat").mockRejectedValue(
      new ApiError("Local Ollama service unreachable", 503)
    );

    renderWithQuery(<DashboardPage />);
    await waitFor(() => {
      expect(screen.getByText("AMD Ryzen 7 7840HS")).toBeInTheDocument();
      expect(screen.getByText("Radeon 780M")).toBeInTheDocument();
    });

    const input = screen.getByLabelText(/Hardware question input/i);
    fireEvent.change(input, { target: { value: "What processor do I have?" } });
    fireEvent.click(screen.getByRole("button", { name: /Ask/i }));

    await waitFor(() => {
      expect(screen.getByText(/Local AI Error/i)).toBeInTheDocument();
      expect(screen.getByText(/Local Ollama service unreachable/i)).toBeInTheDocument();
    });
  });

  it("renders missing/unavailable hardware fields clearly on Hardware Details page", async () => {
    vi.spyOn(hardwareApi, "getHardwareDetails").mockResolvedValue(mockOverview);
    renderWithQuery(<HardwareDetailsPage />);
    await waitFor(() => {
      expect(screen.getByText("AMD Ryzen 7 7840HS")).toBeInTheDocument();
      expect(screen.getAllByText("Unavailable").length).toBeGreaterThan(0);
    });
  });
});
