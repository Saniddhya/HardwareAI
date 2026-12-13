"""Operating system parser for `/etc/os-release`, `/proc/uptime`, and `platform.uname()`."""

from __future__ import annotations

import platform
from typing import Optional

from app.schemas.hardware import OsInfo, make_field, utc_now


class OsParser:
    """Parse Linux distribution and kernel metadata."""

    @staticmethod
    def parse_os_release(raw_text: str) -> dict[str, str]:
        """Parse `/etc/os-release` key=value lines safely."""
        result: dict[str, str] = {}
        for line in raw_text.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            val = val.strip().strip('"').strip("'")
            result[key.strip()] = val
        return result

    @staticmethod
    def parse_uptime(raw_text: str) -> Optional[float]:
        """Parse `/proc/uptime` first token (seconds)."""
        parts = raw_text.strip().split()
        if not parts:
            return None
        try:
            return round(float(parts[0]), 2)
        except ValueError:
            return None

    @staticmethod
    def build_os_info(
        os_release_text: Optional[str] = None,
        uptime_text: Optional[str] = None,
    ) -> OsInfo:
        now = utc_now()
        uname = platform.uname()
        os_rel = OsParser.parse_os_release(os_release_text) if os_release_text else {}
        uptime = OsParser.parse_uptime(uptime_text) if uptime_text else None

        distro_name = os_rel.get("PRETTY_NAME") or os_rel.get("NAME")
        distro_version = os_rel.get("VERSION_ID") or os_rel.get("VERSION")
        distro_id = os_rel.get("ID")

        if uname.system != "Linux" and not distro_name:
            distro_name = f"{uname.system} {uname.release}".strip()
            distro_version = uname.version or uname.release
            distro_id = uname.system.lower()

        return OsInfo(
            distro_name=make_field(
                distro_name,
                source="/etc/os-release" if os_rel else "platform.uname",
                collected_at=now,
            ),
            distro_version=make_field(
                distro_version,
                source="/etc/os-release" if os_rel else "platform.uname",
                collected_at=now,
            ),
            distro_id=make_field(
                distro_id,
                source="/etc/os-release" if os_rel else "platform.uname",
                collected_at=now,
            ),
            kernel_release=make_field(uname.release or None, source="platform.uname", collected_at=now),
            kernel_version=make_field(uname.version or None, source="platform.uname", collected_at=now),
            architecture=make_field(uname.machine or None, source="platform.uname", collected_at=now),
            hostname=make_field(uname.node or None, source="platform.uname", collected_at=now),
            uptime_seconds=make_field(uptime, unit="seconds", source="/proc/uptime", collected_at=now),
            platform_system=make_field(uname.system or None, source="platform.uname", collected_at=now),
            collected_at=now,
            overall_status="verified" if uname.system == "Linux" else "partial",
        )
