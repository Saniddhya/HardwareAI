import type {
  AgentPairResponse,
  AgentStatusResponse,
  ChatResponse,
  ConversationDetail,
  ConversationSummary,
  HardwareCapabilities,
  HardwareSummaryResponse,
  HealthResponse,
  ScanHistoryItem,
  ScanStatusResponse,
  SettingsPayload,
  SystemOverview,
} from "@/types/hardware";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(message: string, status: number, detail?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });

  if (!response.ok) {
    let payload: unknown = null;
    try {
      payload = await response.json();
    } catch {
      payload = await response.text().catch(() => null);
    }
    const detail = (payload as { detail?: unknown })?.detail ?? payload;
    const message =
      typeof detail === "object" && detail !== null && "message" in detail
        ? String((detail as { message: unknown }).message)
        : typeof detail === "string"
        ? detail
        : `Request failed with HTTP ${response.status}`;
    throw new ApiError(message, response.status, detail);
  }

  return (await response.json()) as T;
}

export const hardwareApi = {
  getHealth: () => requestJson<HealthResponse>("/health"),
  pullOllamaModel: () =>
    requestJson<{ status: string; model: string }>("/ollama/pull", { method: "POST" }),
  getAgentStatus: () => requestJson<AgentStatusResponse>("/agent/status"),
  pairAgent: (clientName = "HardwareAI Web Console") =>
    requestJson<AgentPairResponse>("/agent/pair", {
      method: "POST",
      body: JSON.stringify({ client_name: clientName }),
    }),
  startScan: (forceRefresh = true, categories?: string[]) =>
    requestJson<ScanStatusResponse>("/hardware/scan", {
      method: "POST",
      body: JSON.stringify({ force_refresh: forceRefresh, categories: categories ?? null }),
    }),
  getScanStatus: (scanId: string) =>
    requestJson<ScanStatusResponse>(`/hardware/scan/${encodeURIComponent(scanId)}`),
  getScanHistory: () => requestJson<ScanHistoryItem[]>("/hardware/scans"),
  getHardwareSummary: (refresh = false) =>
    requestJson<HardwareSummaryResponse>(`/hardware/summary?refresh=${refresh}`),
  getHardwareDetails: (refresh = false) =>
    requestJson<SystemOverview>(`/hardware/details?refresh=${refresh}`),
  getCapabilities: () =>
    requestJson<HardwareCapabilities>("/hardware/capabilities?refresh=true"),
  clearCache: () =>
    requestJson<{ cleared_entries: number; timestamp: string }>("/cache/clear", {
      method: "POST",
    }),
  sendChat: (message: string, conversationId?: string | null, forceRefresh = false) =>
    requestJson<ChatResponse>("/chat", {
      method: "POST",
      body: JSON.stringify({
        message,
        conversation_id: conversationId ?? null,
        force_refresh: forceRefresh,
      }),
    }),
  listConversations: () => requestJson<ConversationSummary[]>("/conversations"),
  getConversation: (conversationId: string) =>
    requestJson<ConversationDetail>(
      `/conversations/${encodeURIComponent(conversationId)}`
    ),
  deleteConversation: (conversationId: string) =>
    requestJson<{ deleted: boolean }>(
      `/conversations/${encodeURIComponent(conversationId)}`,
      { method: "DELETE" }
    ),
  getSettings: () => requestJson<SettingsPayload>("/settings"),
  updateSettings: (payload: Partial<SettingsPayload>) =>
    requestJson<SettingsPayload>("/settings", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
};
