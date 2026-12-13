"""RAM summary and physical memory topology parsers."""

from __future__ import annotations

import re
from typing import Optional

from app.schemas.hardware import (
    MemoryModule,
    MemorySummary,
    MemoryTopology,
    make_field,
    utc_now,
)

SIZE_UNITS_BYTES = {
    "B": 1,
    "KB": 1000,
    "KIB": 1024,
    "MB": 1024**2,
    "MIB": 1024**2,
    "GB": 1024**3,
    "GIB": 1024**3,
    "TB": 1024**4,
    "TIB": 1024**4,
}


def _parse_size_to_bytes(raw: Optional[str]) -> Optional[int]:
    if not raw:
        return None
    cleaned = raw.strip()
    if cleaned.lower() in {"no module installed", "not installed", "unknown", "none"}:
        return None
    match = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*([A-Za-z]+)$", cleaned)
    if not match:
        return None
    number = float(match.group(1))
    unit = match.group(2).upper()
    multiplier = SIZE_UNITS_BYTES.get(unit)
    if multiplier is None:
        return None
    return int(number * multiplier)


def _parse_mts(raw: Optional[str]) -> Optional[int]:
    if not raw:
        return None
    if raw.strip().lower() in {"unknown", "none", "configured"}:
        return None
    match = re.search(r"([0-9]+)\s*(?:MT/s|MHz)", raw, re.IGNORECASE)
    if not match:
        return None
    return int(match.group(1))


def _clean_dmi_str(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    val = raw.strip()
    if val.lower() in {
        "unknown",
        "not specified",
        "none",
        "no module installed",
        "to be filled by o.e.m.",
        "default string",
    }:
        return None
    return val


class MemoryParser:
    """Parse OS memory summary (`free -b`, `/proc/meminfo`) and physical topology (`dmidecode`)."""

    @staticmethod
    def parse_free_bytes(raw_text: str, source: str = "free -b") -> MemorySummary:
        """Parse `free -b` output strictly."""
        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        mem_vals: Optional[list[int]] = None
        swap_vals: Optional[list[int]] = None

        for line in lines:
            if line.lower().startswith("mem:"):
                parts = line.split()[1:]
                mem_vals = [int(p) for p in parts if p.isdigit()]
            elif line.lower().startswith("swap:"):
                parts = line.split()[1:]
                swap_vals = [int(p) for p in parts if p.isdigit()]

        if not mem_vals or len(mem_vals) < 3:
            raise ValueError("Malformed `free -b` output: missing Mem row.")

        now = utc_now()
        total = mem_vals[0]
        used = mem_vals[1]
        free = mem_vals[2]
        buff_cache = mem_vals[4] if len(mem_vals) >= 5 else None
        available = mem_vals[5] if len(mem_vals) >= 6 else None
        swap_total = swap_vals[0] if swap_vals and len(swap_vals) >= 1 else None
        swap_used = swap_vals[1] if swap_vals and len(swap_vals) >= 2 else None

        return MemorySummary(
            total_bytes=make_field(total, unit="bytes", source=source, collected_at=now),
            available_bytes=make_field(available, unit="bytes", source=source, collected_at=now),
            used_bytes=make_field(used, unit="bytes", source=source, collected_at=now),
            free_bytes=make_field(free, unit="bytes", source=source, collected_at=now),
            cached_bytes=make_field(buff_cache, unit="bytes", source=source, collected_at=now),
            swap_total_bytes=make_field(swap_total, unit="bytes", source=source, collected_at=now),
            swap_used_bytes=make_field(swap_used, unit="bytes", source=source, collected_at=now),
            collected_at=now,
            overall_status="verified",
        )

    @staticmethod
    def parse_proc_meminfo(raw_text: str, source: str = "/proc/meminfo") -> MemorySummary:
        """Parse `/proc/meminfo` (values in kB -> bytes)."""
        kv_kb: dict[str, int] = {}
        for line in raw_text.splitlines():
            if ":" not in line:
                continue
            key, val = line.split(":", 1)
            match = re.match(r"^\s*([0-9]+)\s*kB", val)
            if match:
                kv_kb[key.strip()] = int(match.group(1))

        if "MemTotal" not in kv_kb:
            raise ValueError("Malformed /proc/meminfo: missing MemTotal.")

        now = utc_now()
        total_b = kv_kb["MemTotal"] * 1024
        free_b = kv_kb["MemFree"] * 1024 if "MemFree" in kv_kb else None
        avail_b = kv_kb["MemAvailable"] * 1024 if "MemAvailable" in kv_kb else None
        buffers_b = kv_kb.get("Buffers", 0) * 1024
        cached_b = (kv_kb.get("Cached", 0) + kv_kb.get("SReclaimable", 0)) * 1024
        used_b = (
            max(0, total_b - free_b - buffers_b - cached_b)
            if free_b is not None
            else None
        )
        swap_total_b = kv_kb["SwapTotal"] * 1024 if "SwapTotal" in kv_kb else None
        swap_free_b = kv_kb["SwapFree"] * 1024 if "SwapFree" in kv_kb else None
        swap_used_b = (
            max(0, swap_total_b - swap_free_b)
            if swap_total_b is not None and swap_free_b is not None
            else None
        )

        return MemorySummary(
            total_bytes=make_field(total_b, unit="bytes", source=source, collected_at=now),
            available_bytes=make_field(avail_b, unit="bytes", source=source, collected_at=now),
            used_bytes=make_field(used_b, unit="bytes", source=source, collected_at=now),
            free_bytes=make_field(free_b, unit="bytes", source=source, collected_at=now),
            cached_bytes=make_field(cached_b if cached_b > 0 else None, unit="bytes", source=source, collected_at=now),
            swap_total_bytes=make_field(swap_total_b, unit="bytes", source=source, collected_at=now),
            swap_used_bytes=make_field(swap_used_b, unit="bytes", source=source, collected_at=now),
            collected_at=now,
            overall_status="verified",
        )

    @staticmethod
    def parse_dmidecode_memory(
        raw_text: str,
        source: str = "dmidecode -t 16,17",
    ) -> MemoryTopology:
        """Parse `dmidecode -t 16,17` output into physical memory slots and DIMMs."""
        now = utc_now()
        sections = re.split(r"(?m)^Handle\s+0x[0-9A-Fa-f]+", raw_text)

        total_slots: Optional[int] = None
        max_capacity_bytes: Optional[int] = None
        modules: list[MemoryModule] = []

        for section in sections:
            lines = [line.rstrip() for line in section.splitlines() if line.strip()]
            if not lines:
                continue
            header = "\n".join(lines[:3])
            kv: dict[str, str] = {}
            for line in lines:
                if ":" in line:
                    k, v = line.split(":", 1)
                    kv[k.strip().lower()] = v.strip()

            if "Physical Memory Array" in header:
                if "maximum capacity" in kv:
                    parsed_max = _parse_size_to_bytes(kv["maximum capacity"])
                    if parsed_max is not None:
                        max_capacity_bytes = (max_capacity_bytes or 0) + parsed_max
                if "number of devices" in kv and kv["number of devices"].isdigit():
                    total_slots = (total_slots or 0) + int(kv["number of devices"])

            elif "Memory Device" in header:
                size_raw = kv.get("size", "")
                cap_bytes = _parse_size_to_bytes(size_raw)
                populated = cap_bytes is not None and cap_bytes > 0
                modules.append(
                    MemoryModule(
                        locator=make_field(_clean_dmi_str(kv.get("locator")), source=source, collected_at=now),
                        bank_locator=make_field(_clean_dmi_str(kv.get("bank locator")), source=source, collected_at=now),
                        populated=populated,
                        capacity_bytes=make_field(cap_bytes, unit="bytes", source=source, collected_at=now),
                        speed_mts=make_field(_parse_mts(kv.get("speed")), unit="MT/s", source=source, collected_at=now),
                        configured_speed_mts=make_field(
                            _parse_mts(kv.get("configured memory speed") or kv.get("configured clock speed")),
                            unit="MT/s",
                            source=source,
                            collected_at=now,
                        ),
                        memory_type=make_field(_clean_dmi_str(kv.get("type")), source=source, collected_at=now),
                        form_factor=make_field(_clean_dmi_str(kv.get("form factor")), source=source, collected_at=now),
                        manufacturer=make_field(_clean_dmi_str(kv.get("manufacturer")), source=source, collected_at=now),
                        part_number=make_field(_clean_dmi_str(kv.get("part number")), source=source, collected_at=now),
                    )
                )

        if total_slots is None and modules:
            total_slots = len(modules)

        if total_slots is None and not modules and max_capacity_bytes is None:
            raise ValueError("Malformed or empty dmidecode memory output.")

        occupied_slots = sum(1 for m in modules if m.populated) if modules else None
        available_slots = (
            max(0, total_slots - occupied_slots)
            if total_slots is not None and occupied_slots is not None
            else None
        )

        installed_physical = sum(
            m.capacity_bytes.value for m in modules if m.populated and m.capacity_bytes.value
        )

        # Conservative, evidence-backed upgradeability evaluation
        upgradeable_val: Optional[bool] = None
        upgrade_notes: Optional[str] = None
        if modules and all(
            (m.form_factor.value or "").lower() in {"row of chips", "on board"}
            for m in modules
            if m.populated
        ) and (available_slots == 0):
            upgradeable_val = False
            upgrade_notes = "Memory modules appear soldered (Row of Chips) with 0 available slots."
        elif available_slots is not None and available_slots > 0:
            if max_capacity_bytes is not None and installed_physical >= max_capacity_bytes:
                upgradeable_val = False
                upgrade_notes = "Empty slots exist, but installed memory already reaches reported firmware maximum capacity."
            else:
                upgradeable_val = True
                upgrade_notes = f"{available_slots} unoccupied physical slot(s) detected."
        elif available_slots == 0 and max_capacity_bytes is not None:
            if installed_physical < max_capacity_bytes:
                upgradeable_val = True
                upgrade_notes = (
                    "All slots are occupied, but firmware reports higher maximum supported capacity; "
                    "upgrading requires replacing existing DIMM(s) if not soldered."
                )
            else:
                upgradeable_val = False
                upgrade_notes = "All slots are occupied and installed memory meets firmware maximum capacity."

        overall = "verified" if (total_slots is not None and max_capacity_bytes is not None) else "partial"

        return MemoryTopology(
            total_slots=make_field(total_slots, source=source, collected_at=now),
            occupied_slots=make_field(occupied_slots, source=source, collected_at=now),
            available_slots=make_field(available_slots, source=source, collected_at=now),
            max_capacity_bytes=make_field(max_capacity_bytes, unit="bytes", source=source, collected_at=now),
            upgradeable=make_field(
                upgradeable_val,
                source=source,
                status="verified" if upgradeable_val is not None else "unavailable",
                collected_at=now,
            ),
            upgrade_notes=make_field(upgrade_notes, source=source, collected_at=now),
            modules=modules,
            collected_at=now,
            overall_status=overall,
        )
