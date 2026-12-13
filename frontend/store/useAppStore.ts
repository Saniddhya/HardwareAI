import { create } from "zustand";

export type DashboardSection =
  | "overview"
  | "assistant"
  | "details"
  | "diagnostics"
  | "upgrade"
  | "history"
  | "settings";

interface AppState {
  activeConversationId: string | null;
  activeSection: DashboardSection;
  activeScanId: string | null;
  pairingToken: string | null;
  deviceId: string | null;
  setActiveConversationId: (id: string | null) => void;
  setActiveSection: (section: DashboardSection) => void;
  setActiveScanId: (id: string | null) => void;
  setPairingInfo: (deviceId: string, token: string) => void;
}

export const useAppStore = create<AppState>((set) => ({
  activeConversationId: null,
  activeSection: "assistant",
  activeScanId: null,
  pairingToken: null,
  deviceId: null,
  setActiveConversationId: (id) => set({ activeConversationId: id }),
  setActiveSection: (section) => set({ activeSection: section }),
  setActiveScanId: (id) => set({ activeScanId: id }),
  setPairingInfo: (deviceId, token) => set({ deviceId, pairingToken: token }),
}));
