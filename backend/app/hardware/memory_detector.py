"""RAM summary and physical memory topology detectors."""

from __future__ import annotations

from typing import Optional

from app.parsers.memory_parser import MemoryParser
from app.schemas.hardware import (
    FieldStatus,
    MemorySummary,
    MemoryTopology,
    make_field,
    utc_now,
)
from app.tools.executor import SecureExecutor


def _unavailable_summary(source: str, status: FieldStatus, error: Optional[str]) -> MemorySummary:
    now = utc_now()
    f = lambda: make_field(None, unit="bytes", source=source, status=status, collected_at=now, error=error)
    return MemorySummary(
        total_bytes=f(),
        available_bytes=f(),
        used_bytes=f(),
        free_bytes=f(),
        cached_bytes=f(),
        swap_total_bytes=f(),
        swap_used_bytes=f(),
        collected_at=now,
        overall_status=status,
    )


def _unavailable_topology(source: str, status: FieldStatus, error: Optional[str]) -> MemoryTopology:
    now = utc_now()
    return MemoryTopology(
        total_slots=make_field(None, source=source, status=status, collected_at=now, error=error),
        occupied_slots=make_field(None, source=source, status=status, collected_at=now, error=error),
        available_slots=make_field(None, source=source, status=status, collected_at=now, error=error),
        max_capacity_bytes=make_field(None, unit="bytes", source=source, status=status, collected_at=now, error=error),
        upgradeable=make_field(None, source=source, status=status, collected_at=now, error=error),
        upgrade_notes=make_field(error, source=source, status=status, collected_at=now, error=error),
        modules=[],
        collected_at=now,
        overall_status=status,
    )


class MemoryDetector:
    """Detect both OS memory summary and physical DIMM/slot topology."""

    def __init__(self, executor: SecureExecutor) -> None:
        self.executor = executor

    def detect_summary(self) -> MemorySummary:
        # 1. Primary: /proc/meminfo (always readable without root on Linux)
        proc_res = self.executor.read_system_file("/proc/meminfo")
        if proc_res.status == "ok" and proc_res.content.strip():
            try:
                return MemoryParser.parse_proc_meminfo(proc_res.content)
            except Exception as exc:
                last_err = f"Failed to parse /proc/meminfo: {exc}"
        else:
            last_err = proc_res.error

        # 2. Fallback: free -b
        free_res = self.executor.run_command("free_bytes")
        if free_res.status == "ok" and free_res.stdout.strip():
            try:
                return MemoryParser.parse_free_bytes(free_res.stdout)
            except Exception as exc:
                last_err = f"Failed to parse free -b: {exc}"
        elif free_res.status == "unsupported":
            return _unavailable_summary("free / /proc/meminfo", "unsupported", free_res.error)

        return _unavailable_summary("free / /proc/meminfo", "unavailable", last_err)

    def detect_topology(self) -> MemoryTopology:
        dmi_res = self.executor.run_command("dmidecode_memory")
        if dmi_res.status == "ok" and dmi_res.stdout.strip():
            try:
                return MemoryParser.parse_dmidecode_memory(dmi_res.stdout)
            except Exception as exc:
                return _unavailable_topology("dmidecode -t 16,17", "error", f"Malformed dmidecode output: {exc}")

        if dmi_res.status == "unsupported":
            return _unavailable_topology("dmidecode -t 16,17", "unsupported", dmi_res.error)
        if dmi_res.status == "permission_denied":
            return _unavailable_topology(
                "dmidecode -t 16,17",
                "permission_denied",
                dmi_res.error
                or "Reading physical DIMM slots and maximum RAM capacity requires root or scoped sudo dmidecode access.",
            )
        if dmi_res.status == "missing":
            return _unavailable_topology("dmidecode -t 16,17", "unavailable", dmi_res.error)

        return _unavailable_topology("dmidecode -t 16,17", "unavailable", dmi_res.error)
