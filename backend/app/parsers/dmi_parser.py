"""Motherboard and BIOS parsers for `/sys/class/dmi/id` and `dmidecode`."""

from __future__ import annotations

import re
from typing import Optional

from app.schemas.hardware import BiosInfo, MotherboardInfo, make_field, utc_now

CHASSIS_TYPES = {
    "3": "Desktop",
    "4": "Low Profile Desktop",
    "6": "Mini Tower",
    "7": "Tower",
    "8": "Portable",
    "9": "Laptop",
    "10": "Notebook",
    "11": "Hand Held",
    "13": "All in One",
    "14": "Sub Notebook",
    "30": "Tablet",
    "31": "Convertible",
    "32": "Detachable",
}


def _clean_dmi(val: Optional[str]) -> Optional[str]:
    if not val:
        return None
    cleaned = val.strip()
    if cleaned.lower() in {
        "",
        "none",
        "unknown",
        "not specified",
        "to be filled by o.e.m.",
        "default string",
        "n/a",
    }:
        return None
    return cleaned


class DmiParser:
    """Parse motherboard and BIOS fields from sysfs DMI or dmidecode."""

    @staticmethod
    def parse_motherboard_from_sysfs(
        fields: dict[str, Optional[str]],
        source: str = "/sys/class/dmi/id",
    ) -> MotherboardInfo:
        now = utc_now()
        board_vendor = _clean_dmi(fields.get("board_vendor"))
        board_name = _clean_dmi(fields.get("board_name"))
        board_version = _clean_dmi(fields.get("board_version"))
        sys_vendor = _clean_dmi(fields.get("sys_vendor"))
        product_name = _clean_dmi(fields.get("product_name"))
        chassis_raw = _clean_dmi(fields.get("chassis_type"))
        chassis = CHASSIS_TYPES.get(chassis_raw or "", chassis_raw) if chassis_raw else None

        found = sum(1 for x in (board_vendor, board_name, sys_vendor, product_name) if x)
        overall = "verified" if found >= 2 else ("partial" if found == 1 else "unavailable")

        return MotherboardInfo(
            manufacturer=make_field(board_vendor, source=source, collected_at=now),
            product_name=make_field(board_name, source=source, collected_at=now),
            version=make_field(board_version, source=source, collected_at=now),
            chassis_type=make_field(chassis, source=source, collected_at=now),
            system_vendor=make_field(sys_vendor, source=source, collected_at=now),
            system_product=make_field(product_name, source=source, collected_at=now),
            collected_at=now,
            overall_status=overall,
        )

    @staticmethod
    def parse_bios_from_sysfs(
        fields: dict[str, Optional[str]],
        uefi_boot: Optional[bool] = None,
        source: str = "/sys/class/dmi/id",
    ) -> BiosInfo:
        now = utc_now()
        vendor = _clean_dmi(fields.get("bios_vendor"))
        version = _clean_dmi(fields.get("bios_version"))
        release_date = _clean_dmi(fields.get("bios_date"))

        found = sum(1 for x in (vendor, version, release_date) if x)
        overall = "verified" if found >= 2 else ("partial" if found == 1 else "unavailable")

        return BiosInfo(
            vendor=make_field(vendor, source=source, collected_at=now),
            version=make_field(version, source=source, collected_at=now),
            release_date=make_field(release_date, source=source, collected_at=now),
            uefi_boot=make_field(
                uefi_boot,
                source="/sys/firmware/efi",
                status="verified" if uefi_boot is not None else "unavailable",
                collected_at=now,
            ),
            collected_at=now,
            overall_status=overall,
        )

    @staticmethod
    def parse_dmidecode_baseboard(raw_text: str, source: str = "dmidecode -t 1,2") -> MotherboardInfo:
        now = utc_now()
        sections = re.split(r"(?m)^Handle\s+0x[0-9A-Fa-f]+", raw_text)
        sys_kv: dict[str, str] = {}
        board_kv: dict[str, str] = {}
        for sec in sections:
            lines = [l.strip() for l in sec.splitlines() if l.strip()]
            if not lines:
                continue
            header = "\n".join(lines[:3])
            kv: dict[str, str] = {}
            for l in lines:
                if ":" in l:
                    k, v = l.split(":", 1)
                    kv[k.strip().lower()] = v.strip()
            if "System Information" in header:
                sys_kv = kv
            elif "Base Board Information" in header:
                board_kv = kv

        board_mfg = _clean_dmi(board_kv.get("manufacturer"))
        board_prod = _clean_dmi(board_kv.get("product name"))
        board_ver = _clean_dmi(board_kv.get("version"))
        sys_mfg = _clean_dmi(sys_kv.get("manufacturer"))
        sys_prod = _clean_dmi(sys_kv.get("product name"))
        found = sum(1 for x in (board_mfg, board_prod, sys_mfg, sys_prod) if x)
        return MotherboardInfo(
            manufacturer=make_field(board_mfg, source=source, collected_at=now),
            product_name=make_field(board_prod, source=source, collected_at=now),
            version=make_field(board_ver, source=source, collected_at=now),
            chassis_type=make_field(None, source=source, status="unavailable", collected_at=now),
            system_vendor=make_field(sys_mfg, source=source, collected_at=now),
            system_product=make_field(sys_prod, source=source, collected_at=now),
            collected_at=now,
            overall_status="verified" if found >= 2 else ("partial" if found == 1 else "unavailable"),
        )

    @staticmethod
    def parse_dmidecode_bios(raw_text: str, uefi_boot: Optional[bool] = None, source: str = "dmidecode -t 0") -> BiosInfo:
        now = utc_now()
        kv: dict[str, str] = {}
        for line in raw_text.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                kv[k.strip().lower()] = v.strip()
        vendor = _clean_dmi(kv.get("vendor"))
        version = _clean_dmi(kv.get("version"))
        release_date = _clean_dmi(kv.get("release date"))
        found = sum(1 for x in (vendor, version, release_date) if x)
        return BiosInfo(
            vendor=make_field(vendor, source=source, collected_at=now),
            version=make_field(version, source=source, collected_at=now),
            release_date=make_field(release_date, source=source, collected_at=now),
            uefi_boot=make_field(
                uefi_boot,
                source="/sys/firmware/efi",
                status="verified" if uefi_boot is not None else "unavailable",
                collected_at=now,
            ),
            collected_at=now,
            overall_status="verified" if found >= 2 else ("partial" if found == 1 else "unavailable"),
        )
