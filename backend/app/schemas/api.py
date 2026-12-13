"""API request/response schemas for HardwareAI."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.hardware import (
    BiosInfo,
    CpuInfo,
    GpuInfo,
    HardwareCapabilities,
    MemorySummary,
    MemoryTopology,
    MotherboardInfo,
    OsInfo,
    StorageInfo,
    SystemOverview,
)


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok", "degraded"]
    app_name: str
    version: str
    offline_strict: bool
    database_ok: bool
    ollama_reachable: bool
    configured_model: str
    configured_model_available: bool
    timestamp: datetime


class AgentStatusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent_connected: bool
    paired: bool
    device_id: Optional[str] = None
    hostname: str
    platform_system: str
    os_supported: bool
    backend_healthy: bool
    llm_available: bool
    llm_error: Optional[str] = None
    configured_model: str
    available_models: list[str] = Field(default_factory=list)
    capabilities: HardwareCapabilities
    last_scan_at: Optional[datetime] = None


class AgentPairRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_name: str = Field(default="HardwareAI Web Console", min_length=1, max_length=100)


class AgentPairResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    paired: bool
    device_id: str
    hostname: str
    pairing_token: str
    paired_at: datetime


class ScanCategoryProgress(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str
    label: str
    status: Literal["pending", "running", "completed", "partial", "failed", "unsupported"]
    message: Optional[str] = None
    updated_at: Optional[datetime] = None


class ScanStartRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    categories: Optional[list[str]] = None
    force_refresh: bool = True


class ScanStatusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scan_id: str
    status: Literal["pending", "running", "completed", "partial", "failed"]
    progress_percent: int = Field(ge=0, le=100)
    categories: list[ScanCategoryProgress]
    started_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    overview: Optional[SystemOverview] = None


class ScanHistoryItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scan_id: str
    status: str
    progress_percent: int
    started_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None


class HardwareSummaryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    overview: SystemOverview
    last_scan_at: Optional[datetime] = None


class HardwareDetailsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    os: OsInfo
    cpu: CpuInfo
    memory_summary: MemorySummary
    memory_topology: MemoryTopology
    gpu: GpuInfo
    storage: StorageInfo
    motherboard: MotherboardInfo
    bios: BiosInfo
    capabilities: HardwareCapabilities
    collected_at: datetime
    is_stale: bool
    cache_age_seconds: Optional[float] = None


class ToolExecutionRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    status: Literal["success", "partial", "denied", "error", "unavailable"]
    duration_ms: float
    error: Optional[str] = None
    source_summary: Optional[str] = None


class VerifiedFact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str
    label: str
    value: str
    source: str
    status: str


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=4000)
    conversation_id: Optional[str] = None
    force_refresh: bool = False


class ChatResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: str
    message_id: str
    answer: str
    intent: str
    tool_executions: list[ToolExecutionRecord] = Field(default_factory=list)
    verified_facts: list[VerifiedFact] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    llm_model: str
    llm_available: bool
    cache_age_seconds: Optional[float] = None
    created_at: datetime


class MessageItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    role: Literal["user", "assistant"]
    content: str
    tool_executions: list[ToolExecutionRecord] = Field(default_factory=list)
    verified_facts: list[VerifiedFact] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    created_at: datetime


class ConversationSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    message_count: int
    created_at: datetime
    updated_at: datetime


class ConversationDetail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    messages: list[MessageItem] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class SettingsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ollama_base_url: str
    ollama_model: str
    ollama_timeout_seconds: float = Field(ge=1.0, le=300.0)
    hardware_cache_ttl_seconds: int = Field(ge=10, le=86400)
    allow_sudo_dmidecode: bool
    offline_strict: bool
    app_version: str
    available_models: list[str] = Field(default_factory=list)


class SettingsUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ollama_base_url: Optional[str] = None
    ollama_model: Optional[str] = None
    ollama_timeout_seconds: Optional[float] = Field(default=None, ge=1.0, le=300.0)
    hardware_cache_ttl_seconds: Optional[int] = Field(default=None, ge=10, le=86400)
    allow_sudo_dmidecode: Optional[bool] = None
    offline_strict: Optional[bool] = None


class CacheClearResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cleared_entries: int
    timestamp: datetime
