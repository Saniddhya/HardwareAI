"""CPU hardware detector with structured fallback chain."""

from __future__ import annotations

from typing import Optional

from app.parsers.cpu_parser import CpuParser
from app.schemas.hardware import CpuInfo, FieldStatus, make_field, utc_now
from app.tools.executor import SecureExecutor


def _unavailable_cpu(source: str, status: FieldStatus, error: Optional[str]) -> CpuInfo:
    now = utc_now()
    f = lambda unit=None: make_field(None, unit=unit, source=source, status=status, collected_at=now, error=error)
    return CpuInfo(
        model=f(),
        vendor=f(),
        architecture=f(),
        physical_cores=f(),
        logical_cores=f(),
        threads_per_core=f(),
        sockets=f(),
        base_frequency_mhz=f("MHz"),
        max_frequency_mhz=f("MHz"),
        current_frequency_mhz=f("MHz"),
        cache_l1d=f(),
        cache_l1i=f(),
        cache_l2=f(),
        cache_l3=f(),
        virtualization=f(),
        collected_at=now,
        overall_status=status,
    )


class CpuDetector:
    """Detect CPU hardware using lscpu JSON, lscpu text, and /proc/cpuinfo."""

    def __init__(self, executor: SecureExecutor) -> None:
        self.executor = executor

    def detect(self) -> CpuInfo:
        # 1. Primary: lscpu -J
        res_json = self.executor.run_command("lscpu_json")
        if res_json.status == "ok" and res_json.stdout.strip():
            try:
                return CpuParser.parse_lscpu_json(res_json.stdout)
            except Exception as exc:
                last_err = f"Failed to parse lscpu JSON: {exc}"
        elif res_json.status == "unsupported":
            return _unavailable_cpu("lscpu -J", "unsupported", res_json.error)
        else:
            last_err = res_json.error

        # 2. Fallback: lscpu plain text
        res_text = self.executor.run_command("lscpu_text")
        if res_text.status == "ok" and res_text.stdout.strip():
            try:
                return CpuParser.parse_lscpu_text(res_text.stdout)
            except Exception as exc:
                last_err = f"Failed to parse lscpu text: {exc}"

        # 3. Fallback: /proc/cpuinfo
        proc_res = self.executor.read_system_file("/proc/cpuinfo")
        if proc_res.status == "ok" and proc_res.content.strip():
            try:
                return CpuParser.parse_proc_cpuinfo(proc_res.content)
            except Exception as exc:
                last_err = f"Failed to parse /proc/cpuinfo: {exc}"

        return _unavailable_cpu("lscpu / /proc/cpuinfo", "unavailable", last_err)
