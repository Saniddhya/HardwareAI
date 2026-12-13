"""System utilities, sysfs/procfs, and permission capabilities detector."""

from __future__ import annotations

import os
from pathlib import Path

from app.schemas.hardware import (
    HardwareCapabilities,
    UtilityCapability,
    utc_now,
)
from app.tools.executor import SecureExecutor

INSPECTION_UTILITIES: tuple[tuple[str, bool, bool, str], ...] = (
    ("lscpu", False, True, "CPU architecture, cores, frequency, and cache topology"),
    ("free", False, True, "Operating system memory usage summary"),
    ("lsblk", False, True, "Physical storage devices, partitions, and mount points"),
    ("lspci", False, True, "PCI GPU/VGA controllers and kernel drivers"),
    ("dmidecode", True, False, "Physical RAM slots, max capacity, and fallback DMI tables"),
    ("nvidia-smi", False, True, "NVIDIA dedicated GPU VRAM, driver version, and temperature"),
)


class CapabilitiesDetector:
    """Inspect system utilities, sysfs/procfs readability, and privilege status."""

    def __init__(self, executor: SecureExecutor) -> None:
        self.executor = executor

    def detect(self) -> HardwareCapabilities:
        platform_system = self.executor.platform_system
        os_supported = platform_system == "Linux"
        is_root = hasattr(os, "geteuid") and os.geteuid() == 0

        dmi_readable = (
            os_supported
            and Path("/sys/class/dmi/id/board_name").exists()
            and os.access("/sys/class/dmi/id/board_name", os.R_OK)
        )
        procfs_readable = os_supported and Path("/proc/meminfo").exists() and os.access("/proc/meminfo", os.R_OK)

        utilities: list[UtilityCapability] = []
        missing: list[str] = []
        permission_issues: list[str] = []

        for name, requires_priv, non_root_ok, notes in INSPECTION_UTILITIES:
            path = self.executor.which(name) if os_supported else None
            avail = path is not None
            if not avail:
                missing.append(name)
            elif requires_priv and not is_root and not self.executor.allow_sudo_dmidecode:
                permission_issues.append(
                    f"'{name}' requires root or scoped passwordless sudo for physical DIMM slot / max RAM capacity detection."
                )
            utilities.append(
                UtilityCapability(
                    name=name,
                    available=avail,
                    path=path,
                    requires_privilege=requires_priv,
                    accessible_without_root=non_root_ok,
                    notes=notes,
                )
            )

        if not os_supported:
            permission_issues.append(
                f"Host OS is {platform_system}. Full Linux hardware utilities (lscpu, lsblk, lspci, dmidecode, /proc, /sys) require Linux."
            )

        return HardwareCapabilities(
            os_supported=os_supported,
            platform_system=platform_system,
            root_privileges=is_root,
            dmi_sysfs_readable=dmi_readable,
            procfs_readable=procfs_readable,
            utilities=utilities,
            missing_utilities=missing,
            permission_issues=permission_issues,
            collected_at=utc_now(),
        )
