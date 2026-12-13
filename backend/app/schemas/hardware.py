"""Normalized hardware schemas with provenance and verification status."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Generic, Literal, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field

FieldStatus = Literal[
    "verified",
    "unavailable",
    "permission_denied",
    "unsupported",
    "error",
    "partial",
]

T = TypeVar("T")


def utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


class HardwareField(BaseModel, Generic[T]):
    """Provenance-tracked hardware property."""

    model_config = ConfigDict(extra="forbid")

    value: Optional[T] = None
    unit: Optional[str] = None
    source: str
    status: FieldStatus
    collected_at: datetime = Field(default_factory=utc_now)
    error: Optional[str] = None


def make_field(
    value: Optional[T],
    *,
    source: str,
    status: Optional[FieldStatus] = None,
    unit: Optional[str] = None,
    collected_at: Optional[datetime] = None,
    error: Optional[str] = None,
) -> HardwareField[T]:
    """Build a HardwareField with sensible default status inference."""
    resolved_status: FieldStatus
    if status is not None:
        resolved_status = status
    elif value is not None:
        resolved_status = "verified"
    else:
        resolved_status = "unavailable"
    return HardwareField(
        value=value,
        unit=unit,
        source=source,
        status=resolved_status,
        collected_at=collected_at or utc_now(),
        error=error,
    )


class CpuInfo(BaseModel):
    """Normalized CPU hardware specifications."""

    model_config = ConfigDict(extra="forbid")

    model: HardwareField[str]
    vendor: HardwareField[str]
    architecture: HardwareField[str]
    physical_cores: HardwareField[int]
    logical_cores: HardwareField[int]
    threads_per_core: HardwareField[int]
    sockets: HardwareField[int]
    base_frequency_mhz: HardwareField[float]
    max_frequency_mhz: HardwareField[float]
    current_frequency_mhz: HardwareField[float]
    cache_l1d: HardwareField[str]
    cache_l1i: HardwareField[str]
    cache_l2: HardwareField[str]
    cache_l3: HardwareField[str]
    virtualization: HardwareField[str]
    collected_at: datetime = Field(default_factory=utc_now)
    overall_status: FieldStatus = "verified"


class MemorySummary(BaseModel):
    """Operating system memory usage summary (distinct from physical upgrade topology)."""

    model_config = ConfigDict(extra="forbid")

    total_bytes: HardwareField[int]
    available_bytes: HardwareField[int]
    used_bytes: HardwareField[int]
    free_bytes: HardwareField[int]
    cached_bytes: HardwareField[int]
    swap_total_bytes: HardwareField[int]
    swap_used_bytes: HardwareField[int]
    collected_at: datetime = Field(default_factory=utc_now)
    overall_status: FieldStatus = "verified"


class MemoryModule(BaseModel):
    """Individual physical DIMM / soldered memory module record."""

    model_config = ConfigDict(extra="forbid")

    locator: HardwareField[str]
    bank_locator: HardwareField[str]
    populated: bool
    capacity_bytes: HardwareField[int]
    speed_mts: HardwareField[int]
    configured_speed_mts: HardwareField[int]
    memory_type: HardwareField[str]
    form_factor: HardwareField[str]
    manufacturer: HardwareField[str]
    part_number: HardwareField[str]


class MemoryTopology(BaseModel):
    """Physical memory slots, modules, and motherboard capacity limits."""

    model_config = ConfigDict(extra="forbid")

    total_slots: HardwareField[int]
    occupied_slots: HardwareField[int]
    available_slots: HardwareField[int]
    max_capacity_bytes: HardwareField[int]
    upgradeable: HardwareField[bool]
    upgrade_notes: HardwareField[str]
    modules: list[MemoryModule] = Field(default_factory=list)
    collected_at: datetime = Field(default_factory=utc_now)
    overall_status: FieldStatus = "unavailable"


class GpuDevice(BaseModel):
    """Single GPU adapter record."""

    model_config = ConfigDict(extra="forbid")

    index: int
    name: HardwareField[str]
    vendor: HardwareField[str]
    pci_slot: HardwareField[str]
    pci_id: HardwareField[str]
    classification: HardwareField[Literal["integrated", "discrete", "unknown"]]
    vram_total_mb: HardwareField[int]
    driver: HardwareField[str]
    driver_version: HardwareField[str]
    temperature_c: HardwareField[float]


class GpuInfo(BaseModel):
    """All detected GPU adapters."""

    model_config = ConfigDict(extra="forbid")

    devices: list[GpuDevice] = Field(default_factory=list)
    total_gpus: HardwareField[int]
    collected_at: datetime = Field(default_factory=utc_now)
    overall_status: FieldStatus = "unavailable"


class StoragePartition(BaseModel):
    """Partition or logical volume mounted on a block device."""

    model_config = ConfigDict(extra="forbid")

    name: str
    path: Optional[str] = None
    size_bytes: Optional[int] = None
    filesystem: Optional[str] = None
    mount_points: list[str] = Field(default_factory=list)


class StorageDevice(BaseModel):
    """Physical storage drive record."""

    model_config = ConfigDict(extra="forbid")

    name: HardwareField[str]
    path: HardwareField[str]
    model: HardwareField[str]
    capacity_bytes: HardwareField[int]
    device_type: HardwareField[Literal["nvme", "ssd", "hdd", "emmc", "unknown"]]
    interface: HardwareField[str]
    rotational: HardwareField[bool]
    removable: HardwareField[bool]
    filesystem: HardwareField[str]
    mount_points: list[str] = Field(default_factory=list)
    partitions: list[StoragePartition] = Field(default_factory=list)


class StorageInfo(BaseModel):
    """Aggregated physical storage devices."""

    model_config = ConfigDict(extra="forbid")

    devices: list[StorageDevice] = Field(default_factory=list)
    total_capacity_bytes: HardwareField[int]
    device_count: HardwareField[int]
    collected_at: datetime = Field(default_factory=utc_now)
    overall_status: FieldStatus = "unavailable"


class MotherboardInfo(BaseModel):
    """System baseboard / motherboard identity."""

    model_config = ConfigDict(extra="forbid")

    manufacturer: HardwareField[str]
    product_name: HardwareField[str]
    version: HardwareField[str]
    chassis_type: HardwareField[str]
    system_vendor: HardwareField[str]
    system_product: HardwareField[str]
    collected_at: datetime = Field(default_factory=utc_now)
    overall_status: FieldStatus = "unavailable"


class BiosInfo(BaseModel):
    """System firmware / BIOS metadata."""

    model_config = ConfigDict(extra="forbid")

    vendor: HardwareField[str]
    version: HardwareField[str]
    release_date: HardwareField[str]
    uefi_boot: HardwareField[bool]
    collected_at: datetime = Field(default_factory=utc_now)
    overall_status: FieldStatus = "unavailable"


class OsInfo(BaseModel):
    """Operating system & kernel metadata."""

    model_config = ConfigDict(extra="forbid")

    distro_name: HardwareField[str]
    distro_version: HardwareField[str]
    distro_id: HardwareField[str]
    kernel_release: HardwareField[str]
    kernel_version: HardwareField[str]
    architecture: HardwareField[str]
    hostname: HardwareField[str]
    uptime_seconds: HardwareField[float]
    platform_system: HardwareField[str]
    collected_at: datetime = Field(default_factory=utc_now)
    overall_status: FieldStatus = "verified"


class UtilityCapability(BaseModel):
    """Availability & permission state of an underlying Linux inspection utility."""

    model_config = ConfigDict(extra="forbid")

    name: str
    available: bool
    path: Optional[str] = None
    requires_privilege: bool = False
    accessible_without_root: bool = True
    notes: Optional[str] = None


class HardwareCapabilities(BaseModel):
    """Diagnostic summary of platform support, utilities, and permissions."""

    model_config = ConfigDict(extra="forbid")

    os_supported: bool
    platform_system: str
    root_privileges: bool
    dmi_sysfs_readable: bool
    procfs_readable: bool
    utilities: list[UtilityCapability] = Field(default_factory=list)
    missing_utilities: list[str] = Field(default_factory=list)
    permission_issues: list[str] = Field(default_factory=list)
    collected_at: datetime = Field(default_factory=utc_now)


class SystemOverview(BaseModel):
    """Unified normalized hardware snapshot across all subsystems."""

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
    collected_at: datetime = Field(default_factory=utc_now)
    is_stale: bool = False
    cache_age_seconds: Optional[float] = None
