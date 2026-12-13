"""Motherboard and BIOS detector via /sys/class/dmi/id with dmidecode fallback."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from app.parsers.dmi_parser import DmiParser
from app.schemas.hardware import BiosInfo, FieldStatus, MotherboardInfo, make_field, utc_now
from app.tools.executor import SecureExecutor

DMI_FIELDS = (
    "board_vendor",
    "board_name",
    "board_version",
    "sys_vendor",
    "product_name",
    "chassis_type",
    "bios_vendor",
    "bios_version",
    "bios_date",
)


def _unavailable_motherboard(source: str, status: FieldStatus, error: Optional[str]) -> MotherboardInfo:
    now = utc_now()
    f = lambda: make_field(None, source=source, status=status, collected_at=now, error=error)
    return MotherboardInfo(
        manufacturer=f(),
        product_name=f(),
        version=f(),
        chassis_type=f(),
        system_vendor=f(),
        system_product=f(),
        collected_at=now,
        overall_status=status,
    )


def _unavailable_bios(source: str, status: FieldStatus, error: Optional[str]) -> BiosInfo:
    now = utc_now()
    f = lambda: make_field(None, source=source, status=status, collected_at=now, error=error)
    return BiosInfo(
        vendor=f(),
        version=f(),
        release_date=f(),
        uefi_boot=f(),
        collected_at=now,
        overall_status=status,
    )


class DmiDetector:
    """Detect motherboard and BIOS metadata without requiring root when sysfs is readable."""

    def __init__(self, executor: SecureExecutor) -> None:
        self.executor = executor

    def _read_sysfs_dmi(self) -> tuple[dict[str, Optional[str]], bool]:
        values: dict[str, Optional[str]] = {}
        any_ok = False
        for key in DMI_FIELDS:
            res = self.executor.read_system_file(f"/sys/class/dmi/id/{key}")
            if res.status == "ok":
                values[key] = res.content
                any_ok = True
            else:
                values[key] = None
        return values, any_ok

    def _detect_uefi(self) -> Optional[bool]:
        if self.executor.platform_system != "Linux":
            return None
        return Path("/sys/firmware/efi").exists()

    def detect_motherboard(self) -> MotherboardInfo:
        if self.executor.platform_system != "Linux":
            return _unavailable_motherboard(
                "/sys/class/dmi/id",
                "unsupported",
                f"DMI sysfs is unsupported on {self.executor.platform_system}.",
            )

        fields, any_ok = self._read_sysfs_dmi()
        if any_ok:
            info = DmiParser.parse_motherboard_from_sysfs(fields)
            if info.overall_status != "unavailable":
                return info

        dmi_res = self.executor.run_command("dmidecode_baseboard")
        if dmi_res.status == "ok" and dmi_res.stdout.strip():
            return DmiParser.parse_dmidecode_baseboard(dmi_res.stdout)
        if dmi_res.status == "permission_denied":
            return _unavailable_motherboard(
                "/sys/class/dmi/id / dmidecode",
                "permission_denied",
                dmi_res.error,
            )
        return _unavailable_motherboard(
            "/sys/class/dmi/id",
            "unavailable",
            dmi_res.error or "Motherboard DMI information unavailable.",
        )

    def detect_bios(self) -> BiosInfo:
        if self.executor.platform_system != "Linux":
            return _unavailable_bios(
                "/sys/class/dmi/id",
                "unsupported",
                f"BIOS DMI sysfs is unsupported on {self.executor.platform_system}.",
            )

        uefi = self._detect_uefi()
        fields, any_ok = self._read_sysfs_dmi()
        if any_ok:
            info = DmiParser.parse_bios_from_sysfs(fields, uefi_boot=uefi)
            if info.overall_status != "unavailable":
                return info

        dmi_res = self.executor.run_command("dmidecode_bios")
        if dmi_res.status == "ok" and dmi_res.stdout.strip():
            return DmiParser.parse_dmidecode_bios(dmi_res.stdout, uefi_boot=uefi)
        if dmi_res.status == "permission_denied":
            return _unavailable_bios(
                "/sys/class/dmi/id / dmidecode",
                "permission_denied",
                dmi_res.error,
            )
        return _unavailable_bios(
            "/sys/class/dmi/id",
            "unavailable",
            dmi_res.error or "BIOS DMI information unavailable.",
        )
