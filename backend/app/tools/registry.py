"""Fixed hardware tool registry with strict argument and output validation."""

from __future__ import annotations

import time
from typing import Any, Callable, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.orm import Session

from app.core.logging import log_security_event
from app.services.hardware_service import HardwareService
from app.tools.executor import reject_dangerous_input, validate_device_id


class BasicToolArgs(BaseModel):
    """Arguments accepted by standard read-only hardware tools."""

    model_config = ConfigDict(extra="forbid")

    refresh: bool = False


class StorageToolArgs(BaseModel):
    """Arguments accepted by get_storage_info (optional validated device filter)."""

    model_config = ConfigDict(extra="forbid")

    refresh: bool = False
    device_name: Optional[str] = Field(default=None, max_length=64)


class ToolSpec(BaseModel):
    """Metadata describing a registered fixed tool."""

    model_config = ConfigDict(extra="forbid")

    name: str
    description: str
    args_schema_name: str
    output_schema_name: str
    timeout_seconds: float = 5.0


class ToolInvocationResult(BaseModel):
    """Validated result from executing a registered tool."""

    model_config = ConfigDict(extra="forbid")

    tool_name: str
    arguments: dict[str, Any]
    status: Literal["success", "partial", "denied", "error", "unavailable"]
    duration_ms: float
    data: Optional[dict[str, Any]] = None
    cache_age_seconds: Optional[float] = None
    error: Optional[str] = None
    source_summary: Optional[str] = None


class ToolRegistry:
    """Fixed registry of the 10 allowed HardwareAI inspection tools."""

    TOOL_NAMES: tuple[str, ...] = (
        "get_cpu_info",
        "get_memory_summary",
        "get_memory_topology",
        "get_gpu_info",
        "get_storage_info",
        "get_motherboard_info",
        "get_bios_info",
        "get_os_info",
        "get_system_overview",
        "get_hardware_capabilities",
    )

    def __init__(self, hardware_service: HardwareService) -> None:
        self.hardware_service = hardware_service
        self._specs: dict[str, tuple[ToolSpec, type[BaseModel], Callable[..., tuple[BaseModel, Optional[float]]]]] = {
            "get_cpu_info": (
                ToolSpec(
                    name="get_cpu_info",
                    description="Get CPU model, vendor, architecture, physical/logical cores, frequencies, and cache sizes.",
                    args_schema_name="BasicToolArgs",
                    output_schema_name="CpuInfo",
                ),
                BasicToolArgs,
                lambda args, session: self.hardware_service.get_category("cpu", session=session, refresh=args.refresh),
            ),
            "get_memory_summary": (
                ToolSpec(
                    name="get_memory_summary",
                    description="Get OS memory usage (total, available, used, free, cached, swap).",
                    args_schema_name="BasicToolArgs",
                    output_schema_name="MemorySummary",
                ),
                BasicToolArgs,
                lambda args, session: self.hardware_service.get_category("memory_summary", session=session, refresh=args.refresh),
            ),
            "get_memory_topology": (
                ToolSpec(
                    name="get_memory_topology",
                    description="Get physical RAM slots, occupied/available slots, DIMM modules, speeds, and motherboard max capacity.",
                    args_schema_name="BasicToolArgs",
                    output_schema_name="MemoryTopology",
                ),
                BasicToolArgs,
                lambda args, session: self.hardware_service.get_category("memory_topology", session=session, refresh=args.refresh),
            ),
            "get_gpu_info": (
                ToolSpec(
                    name="get_gpu_info",
                    description="Get GPU models, vendors, integrated/discrete classification, drivers, and dedicated VRAM where available.",
                    args_schema_name="BasicToolArgs",
                    output_schema_name="GpuInfo",
                ),
                BasicToolArgs,
                lambda args, session: self.hardware_service.get_category("gpu", session=session, refresh=args.refresh),
            ),
            "get_storage_info": (
                ToolSpec(
                    name="get_storage_info",
                    description="Get physical storage drives (NVMe/SSD/HDD), capacities, interfaces, partitions, and mount points.",
                    args_schema_name="StorageToolArgs",
                    output_schema_name="StorageInfo",
                ),
                StorageToolArgs,
                self._exec_storage,
            ),
            "get_motherboard_info": (
                ToolSpec(
                    name="get_motherboard_info",
                    description="Get motherboard manufacturer, product name, board version, and chassis type.",
                    args_schema_name="BasicToolArgs",
                    output_schema_name="MotherboardInfo",
                ),
                BasicToolArgs,
                lambda args, session: self.hardware_service.get_category("motherboard", session=session, refresh=args.refresh),
            ),
            "get_bios_info": (
                ToolSpec(
                    name="get_bios_info",
                    description="Get BIOS/UEFI vendor, version, release date, and boot mode.",
                    args_schema_name="BasicToolArgs",
                    output_schema_name="BiosInfo",
                ),
                BasicToolArgs,
                lambda args, session: self.hardware_service.get_category("bios", session=session, refresh=args.refresh),
            ),
            "get_os_info": (
                ToolSpec(
                    name="get_os_info",
                    description="Get Linux distribution, kernel version, architecture, hostname, and uptime.",
                    args_schema_name="BasicToolArgs",
                    output_schema_name="OsInfo",
                ),
                BasicToolArgs,
                lambda args, session: self.hardware_service.get_category("os", session=session, refresh=args.refresh),
            ),
            "get_system_overview": (
                ToolSpec(
                    name="get_system_overview",
                    description="Get the complete normalized hardware snapshot across CPU, RAM, GPU, storage, motherboard, BIOS, OS, and capabilities.",
                    args_schema_name="BasicToolArgs",
                    output_schema_name="SystemOverview",
                ),
                BasicToolArgs,
                self._exec_overview,
            ),
            "get_hardware_capabilities": (
                ToolSpec(
                    name="get_hardware_capabilities",
                    description="Get available/missing Linux utilities, sysfs/procfs readability, and permission issues.",
                    args_schema_name="BasicToolArgs",
                    output_schema_name="HardwareCapabilities",
                ),
                BasicToolArgs,
                lambda args, session: self.hardware_service.get_category("capabilities", session=session, refresh=args.refresh),
            ),
        }

    def list_specs(self) -> list[ToolSpec]:
        """Return metadata for all allowed tools."""
        return [entry[0] for entry in self._specs.values()]

    def _exec_overview(
        self,
        args: BasicToolArgs,
        session: Optional[Session],
    ) -> tuple[BaseModel, Optional[float]]:
        overview = self.hardware_service.get_system_overview(session=session, refresh=args.refresh)
        return overview, overview.cache_age_seconds

    def _exec_storage(
        self,
        args: StorageToolArgs,
        session: Optional[Session],
    ) -> tuple[BaseModel, Optional[float]]:
        storage, age = self.hardware_service.get_category("storage", session=session, refresh=args.refresh)
        if args.device_name:
            discovered = [d.name.value for d in storage.devices if d.name.value]  # type: ignore[attr-defined]
            valid_name = validate_device_id(args.device_name, discovered)
            filtered = [d for d in storage.devices if d.name.value == valid_name]  # type: ignore[attr-defined]
            storage = storage.model_copy(update={"devices": filtered})
        return storage, age

    def execute(
        self,
        tool_name: str,
        raw_args: Optional[dict[str, Any]] = None,
        *,
        session: Optional[Session] = None,
    ) -> ToolInvocationResult:
        """Validate tool name + arguments and execute safely."""
        start = time.perf_counter()
        args_dict = raw_args if raw_args is not None else {}

        try:
            reject_dangerous_input(tool_name, "tool_name")
        except ValueError as exc:
            return ToolInvocationResult(
                tool_name=tool_name,
                arguments=args_dict,
                status="denied",
                duration_ms=round((time.perf_counter() - start) * 1000.0, 2),
                error=str(exc),
            )

        if tool_name not in self._specs:
            log_security_event("tool_denied_unknown", {"tool_name": tool_name}, allowed=False)
            return ToolInvocationResult(
                tool_name=tool_name,
                arguments=args_dict,
                status="denied",
                duration_ms=round((time.perf_counter() - start) * 1000.0, 2),
                error=f"Tool '{tool_name}' is not in the fixed allow-listed tool registry.",
            )

        spec, args_model, fn = self._specs[tool_name]
        try:
            if not isinstance(args_dict, dict):
                raise ValueError("Tool arguments must be a JSON object.")
            for k, v in args_dict.items():
                if isinstance(v, str):
                    reject_dangerous_input(v, f"arg:{k}")
            validated_args = args_model.model_validate(args_dict)
        except (ValidationError, ValueError) as exc:
            log_security_event(
                "tool_denied_invalid_args",
                {"tool_name": tool_name, "error": str(exc)},
                allowed=False,
            )
            return ToolInvocationResult(
                tool_name=tool_name,
                arguments=args_dict if isinstance(args_dict, dict) else {},
                status="denied",
                duration_ms=round((time.perf_counter() - start) * 1000.0, 2),
                error=f"Invalid tool arguments: {exc}",
            )

        try:
            model_out, cache_age = fn(validated_args, session)
            duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
            overall = getattr(model_out, "overall_status", "verified")
            if overall in ("unavailable", "permission_denied", "unsupported"):
                exec_status: Literal["success", "partial", "denied", "error", "unavailable"] = "unavailable"
            elif overall == "partial":
                exec_status = "partial"
            elif overall == "error":
                exec_status = "error"
            else:
                exec_status = "success"

            log_security_event(
                "tool_executed",
                {"tool_name": tool_name, "status": exec_status, "duration_ms": duration_ms},
                allowed=True,
            )
            return ToolInvocationResult(
                tool_name=tool_name,
                arguments=validated_args.model_dump(mode="json"),
                status=exec_status,
                duration_ms=duration_ms,
                data=model_out.model_dump(mode="json"),
                cache_age_seconds=cache_age,
                source_summary=spec.output_schema_name,
            )
        except ValueError as exc:
            return ToolInvocationResult(
                tool_name=tool_name,
                arguments=validated_args.model_dump(mode="json"),
                status="denied",
                duration_ms=round((time.perf_counter() - start) * 1000.0, 2),
                error=str(exc),
            )
        except Exception as exc:
            return ToolInvocationResult(
                tool_name=tool_name,
                arguments=validated_args.model_dump(mode="json"),
                status="error",
                duration_ms=round((time.perf_counter() - start) * 1000.0, 2),
                error=str(exc),
            )
