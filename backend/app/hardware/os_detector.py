"""Operating system hardware detector."""

from __future__ import annotations

from app.parsers.os_parser import OsParser
from app.schemas.hardware import OsInfo
from app.tools.executor import SecureExecutor


class OsDetector:
    """Detect Linux distribution, kernel, hostname, and uptime."""

    def __init__(self, executor: SecureExecutor) -> None:
        self.executor = executor

    def detect(self) -> OsInfo:
        os_rel = self.executor.read_system_file("/etc/os-release")
        uptime = self.executor.read_system_file("/proc/uptime")
        return OsParser.build_os_info(
            os_release_text=os_rel.content if os_rel.status == "ok" else None,
            uptime_text=uptime.content if uptime.status == "ok" else None,
        )
