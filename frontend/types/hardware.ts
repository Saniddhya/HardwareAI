export type FieldStatus =
  | "verified"
  | "unavailable"
  | "permission_denied"
  | "unsupported"
  | "error"
  | "partial";

export interface HardwareField<T = unknown> {
  value: T | null;
  unit: string | null;
  source: string;
  status: FieldStatus;
  collected_at: string;
  error: string | null;
}

export interface CpuInfo {
  model: HardwareField<string>;
  vendor: HardwareField<string>;
  architecture: HardwareField<string>;
  physical_cores: HardwareField<number>;
  logical_cores: HardwareField<number>;
  threads_per_core: HardwareField<number>;
  sockets: HardwareField<number>;
  base_frequency_mhz: HardwareField<number>;
  max_frequency_mhz: HardwareField<number>;
  current_frequency_mhz: HardwareField<number>;
  cache_l1d: HardwareField<string>;
  cache_l1i: HardwareField<string>;
  cache_l2: HardwareField<string>;
  cache_l3: HardwareField<string>;
  virtualization: HardwareField<string>;
  collected_at: string;
  overall_status: FieldStatus;
}

export interface MemorySummary {
  total_bytes: HardwareField<number>;
  available_bytes: HardwareField<number>;
  used_bytes: HardwareField<number>;
  free_bytes: HardwareField<number>;
  cached_bytes: HardwareField<number>;
  swap_total_bytes: HardwareField<number>;
  swap_used_bytes: HardwareField<number>;
  collected_at: string;
  overall_status: FieldStatus;
}

export interface MemoryModule {
  locator: HardwareField<string>;
  bank_locator: HardwareField<string>;
  populated: boolean;
  capacity_bytes: HardwareField<number>;
  speed_mts: HardwareField<number>;
  configured_speed_mts: HardwareField<number>;
  memory_type: HardwareField<string>;
  form_factor: HardwareField<string>;
  manufacturer: HardwareField<string>;
  part_number: HardwareField<string>;
}

export interface MemoryTopology {
  total_slots: HardwareField<number>;
  occupied_slots: HardwareField<number>;
  available_slots: HardwareField<number>;
  max_capacity_bytes: HardwareField<number>;
  upgradeable: HardwareField<boolean>;
  upgrade_notes: HardwareField<string>;
  modules: MemoryModule[];
  collected_at: string;
  overall_status: FieldStatus;
}

export interface GpuDevice {
  index: number;
  name: HardwareField<string>;
  vendor: HardwareField<string>;
  pci_slot: HardwareField<string>;
  pci_id: HardwareField<string>;
  classification: HardwareField<"integrated" | "discrete" | "unknown">;
  vram_total_mb: HardwareField<number>;
  driver: HardwareField<string>;
  driver_version: HardwareField<string>;
  temperature_c: HardwareField<number>;
}

export interface GpuInfo {
  devices: GpuDevice[];
  total_gpus: HardwareField<number>;
  collected_at: string;
  overall_status: FieldStatus;
}

export interface StoragePartition {
  name: string;
  path: string | null;
  size_bytes: number | null;
  filesystem: string | null;
  mount_points: string[];
}

export interface StorageDevice {
  name: HardwareField<string>;
  path: HardwareField<string>;
  model: HardwareField<string>;
  capacity_bytes: HardwareField<number>;
  device_type: HardwareField<"nvme" | "ssd" | "hdd" | "emmc" | "unknown">;
  interface: HardwareField<string>;
  rotational: HardwareField<boolean>;
  removable: HardwareField<boolean>;
  filesystem: HardwareField<string>;
  mount_points: string[];
  partitions: StoragePartition[];
}

export interface StorageInfo {
  devices: StorageDevice[];
  total_capacity_bytes: HardwareField<number>;
  device_count: HardwareField<number>;
  collected_at: string;
  overall_status: FieldStatus;
}

export interface MotherboardInfo {
  manufacturer: HardwareField<string>;
  product_name: HardwareField<string>;
  version: HardwareField<string>;
  chassis_type: HardwareField<string>;
  system_vendor: HardwareField<string>;
  system_product: HardwareField<string>;
  collected_at: string;
  overall_status: FieldStatus;
}

export interface BiosInfo {
  vendor: HardwareField<string>;
  version: HardwareField<string>;
  release_date: HardwareField<string>;
  uefi_boot: HardwareField<boolean>;
  collected_at: string;
  overall_status: FieldStatus;
}

export interface OsInfo {
  distro_name: HardwareField<string>;
  distro_version: HardwareField<string>;
  distro_id: HardwareField<string>;
  kernel_release: HardwareField<string>;
  kernel_version: HardwareField<string>;
  architecture: HardwareField<string>;
  hostname: HardwareField<string>;
  uptime_seconds: HardwareField<number>;
  platform_system: HardwareField<string>;
  collected_at: string;
  overall_status: FieldStatus;
}

export interface UtilityCapability {
  name: string;
  available: boolean;
  path: string | null;
  requires_privilege: boolean;
  accessible_without_root: boolean;
  notes: string | null;
}

export interface HardwareCapabilities {
  os_supported: boolean;
  platform_system: string;
  root_privileges: boolean;
  dmi_sysfs_readable: boolean;
  procfs_readable: boolean;
  utilities: UtilityCapability[];
  missing_utilities: string[];
  permission_issues: string[];
  collected_at: string;
}

export interface SystemOverview {
  os: OsInfo;
  cpu: CpuInfo;
  memory_summary: MemorySummary;
  memory_topology: MemoryTopology;
  gpu: GpuInfo;
  storage: StorageInfo;
  motherboard: MotherboardInfo;
  bios: BiosInfo;
  capabilities: HardwareCapabilities;
  collected_at: string;
  is_stale: boolean;
  cache_age_seconds: number | null;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  app_name: string;
  version: string;
  offline_strict: boolean;
  database_ok: boolean;
  ollama_reachable: boolean;
  configured_model: string;
  configured_model_available: boolean;
  timestamp: string;
}

export interface AgentStatusResponse {
  agent_connected: boolean;
  paired: boolean;
  device_id: string | null;
  hostname: string;
  platform_system: string;
  os_supported: boolean;
  backend_healthy: boolean;
  llm_available: boolean;
  llm_error: string | null;
  configured_model: string;
  available_models: string[];
  capabilities: HardwareCapabilities;
  last_scan_at: string | null;
}

export interface AgentPairResponse {
  paired: boolean;
  device_id: string;
  hostname: string;
  pairing_token: string;
  paired_at: string;
}

export interface ScanCategoryProgress {
  category: string;
  label: string;
  status: "pending" | "running" | "completed" | "partial" | "failed" | "unsupported";
  message: string | null;
  updated_at: string | null;
}

export interface ScanStatusResponse {
  scan_id: string;
  status: "pending" | "running" | "completed" | "partial" | "failed";
  progress_percent: number;
  categories: ScanCategoryProgress[];
  started_at: string;
  completed_at: string | null;
  error: string | null;
  overview: SystemOverview | null;
}

export interface ScanHistoryItem {
  scan_id: string;
  status: string;
  progress_percent: number;
  started_at: string;
  completed_at: string | null;
  error: string | null;
}

export interface HardwareSummaryResponse {
  overview: SystemOverview;
  last_scan_at: string | null;
}

export interface ToolExecutionRecord {
  tool_name: string;
  arguments: Record<string, unknown>;
  status: "success" | "partial" | "denied" | "error" | "unavailable";
  duration_ms: number;
  error: string | null;
  source_summary: string | null;
}

export interface VerifiedFact {
  category: string;
  label: string;
  value: string;
  source: string;
  status: string;
}

export interface ChatResponse {
  conversation_id: string;
  message_id: string;
  answer: string;
  intent: string;
  tool_executions: ToolExecutionRecord[];
  verified_facts: VerifiedFact[];
  limitations: string[];
  llm_model: string;
  llm_available: boolean;
  cache_age_seconds: number | null;
  created_at: string;
}

export interface MessageItem {
  id: string;
  role: "user" | "assistant";
  content: string;
  tool_executions: ToolExecutionRecord[];
  verified_facts: VerifiedFact[];
  limitations: string[];
  created_at: string;
}

export interface ConversationSummary {
  id: string;
  title: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail {
  id: string;
  title: string;
  messages: MessageItem[];
  created_at: string;
  updated_at: string;
}

export interface SettingsPayload {
  ollama_base_url: string;
  ollama_model: string;
  ollama_timeout_seconds: number;
  hardware_cache_ttl_seconds: number;
  allow_sudo_dmidecode: boolean;
  offline_strict: boolean;
  app_version: string;
  available_models: string[];
}
