"""CPU parser supporting lscpu JSON, lscpu text, and /proc/cpuinfo."""

from __future__ import annotations

import json
import re
from typing import Optional

from app.schemas.hardware import CpuInfo, HardwareField, make_field, utc_now


def _parse_float(value: Optional[str]) -> Optional[float]:
    if not value:
        return None
    cleaned = re.sub(r"[^0-9.]", "", str(value))
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def _parse_int(value: Optional[str]) -> Optional[int]:
    if value is None:
        return None
    cleaned = re.sub(r"[^0-9]", "", str(value))
    if not cleaned:
        return None
    try:
        return int(cleaned)
    except ValueError:
        return None


class CpuParser:
    """Parse Linux CPU metadata from lscpu and /proc/cpuinfo."""

    @staticmethod
    def parse_lscpu_json(raw_json: str, source: str = "lscpu -J") -> CpuInfo:
        """Parse structured `lscpu -J` JSON output."""
        data = json.loads(raw_json)
        entries = data.get("lscpu")
        if not isinstance(entries, list):
            raise ValueError("Malformed lscpu JSON: missing 'lscpu' list.")

        kv: dict[str, str] = {}
        for item in entries:
            if isinstance(item, dict) and "field" in item and "data" in item:
                key = str(item["field"]).rstrip(":").strip().lower()
                kv[key] = str(item["data"]).strip()

        return CpuParser._build_from_kv(kv, source=source)

    @staticmethod
    def parse_lscpu_text(raw_text: str, source: str = "lscpu") -> CpuInfo:
        """Parse plain-text `lscpu` output."""
        kv: dict[str, str] = {}
        for line in raw_text.splitlines():
            if ":" not in line:
                continue
            key, val = line.split(":", 1)
            kv[key.strip().lower()] = val.strip()
        if not kv:
            raise ValueError("Malformed lscpu text output: no key-value fields found.")
        return CpuParser._build_from_kv(kv, source=source)

    @staticmethod
    def parse_proc_cpuinfo(raw_text: str, source: str = "/proc/cpuinfo") -> CpuInfo:
        """Fallback parser for `/proc/cpuinfo` when `lscpu` is unavailable."""
        blocks = [b.strip() for b in raw_text.strip().split("\n\n") if b.strip()]
        if not blocks:
            raise ValueError("Malformed or empty /proc/cpuinfo.")

        logical_cores = 0
        core_ids: set[tuple[str, str]] = set()
        first_kv: dict[str, str] = {}
        mhz_values: list[float] = []

        for block in blocks:
            block_kv: dict[str, str] = {}
            for line in block.splitlines():
                if ":" not in line:
                    continue
                k, v = line.split(":", 1)
                block_kv[k.strip().lower()] = v.strip()
            if "processor" in block_kv:
                logical_cores += 1
            if not first_kv:
                first_kv = block_kv
            phys_id = block_kv.get("physical id", "0")
            core_id = block_kv.get("core id")
            if core_id is not None:
                core_ids.add((phys_id, core_id))
            mhz = _parse_float(block_kv.get("cpu mhz"))
            if mhz is not None:
                mhz_values.append(mhz)

        model = first_kv.get("model name") or first_kv.get("hardware")
        vendor = first_kv.get("vendor_id")
        cpu_cores_field = _parse_int(first_kv.get("cpu cores"))
        physical_cores = len(core_ids) if core_ids else cpu_cores_field
        logical = logical_cores or None
        threads_per_core = (
            max(1, logical // physical_cores)
            if logical and physical_cores and physical_cores > 0
            else None
        )
        current_mhz = round(sum(mhz_values) / len(mhz_values), 2) if mhz_values else None
        cache_size = first_kv.get("cache size")

        now = utc_now()
        return CpuInfo(
            model=make_field(model, source=source, collected_at=now),
            vendor=make_field(vendor, source=source, collected_at=now),
            architecture=make_field(None, source=source, status="unavailable", collected_at=now),
            physical_cores=make_field(physical_cores, source=source, collected_at=now),
            logical_cores=make_field(logical, source=source, collected_at=now),
            threads_per_core=make_field(threads_per_core, source=source, collected_at=now),
            sockets=make_field(None, source=source, status="unavailable", collected_at=now),
            base_frequency_mhz=make_field(None, source=source, status="unavailable", collected_at=now),
            max_frequency_mhz=make_field(None, source=source, status="unavailable", collected_at=now),
            current_frequency_mhz=make_field(current_mhz, unit="MHz", source=source, collected_at=now),
            cache_l1d=make_field(None, source=source, status="unavailable", collected_at=now),
            cache_l1i=make_field(None, source=source, status="unavailable", collected_at=now),
            cache_l2=make_field(None, source=source, status="unavailable", collected_at=now),
            cache_l3=make_field(cache_size, source=source, collected_at=now),
            virtualization=make_field(None, source=source, status="unavailable", collected_at=now),
            collected_at=now,
            overall_status="partial" if model else "unavailable",
        )

    @staticmethod
    def _build_from_kv(kv: dict[str, str], source: str) -> CpuInfo:
        now = utc_now()
        model = kv.get("model name")
        vendor = kv.get("vendor id")
        arch = kv.get("architecture")
        cores_per_socket = _parse_int(kv.get("core(s) per socket"))
        sockets = _parse_int(kv.get("socket(s)"))
        threads_per_core = _parse_int(kv.get("thread(s) per core"))
        logical_cores = _parse_int(kv.get("cpu(s)"))

        physical_cores: Optional[int] = None
        if cores_per_socket and sockets:
            physical_cores = cores_per_socket * sockets
        elif logical_cores and threads_per_core and threads_per_core > 0:
            physical_cores = logical_cores // threads_per_core

        max_mhz = _parse_float(kv.get("cpu max mhz"))
        min_mhz = _parse_float(kv.get("cpu min mhz"))
        cur_mhz = _parse_float(kv.get("cpu mhz"))

        # Check model string for base frequency like "@ 2.40GHz" when base is absent
        base_mhz: Optional[float] = None
        if model:
            ghz_match = re.search(r"@\s*([0-9]+(?:\.[0-9]+)?)\s*GHz", model, re.IGNORECASE)
            if ghz_match:
                base_mhz = round(float(ghz_match.group(1)) * 1000.0, 2)
        if base_mhz is None and cur_mhz is not None and max_mhz is None:
            base_mhz = cur_mhz
        if cur_mhz is None and min_mhz is not None and max_mhz is not None:
            cur_mhz = None  # keep distinct unless scaling MHz is reported

        # Handle "CPU scaling MHz: 45%" vs actual MHz
        if cur_mhz is None and "cpu mhz" in kv:
            cur_mhz = _parse_float(kv.get("cpu mhz"))

        fields_present = sum(
            1
            for v in (model, vendor, arch, physical_cores, logical_cores)
            if v is not None
        )
        overall_status = (
            "verified"
            if fields_present >= 4
            else ("partial" if fields_present > 0 else "unavailable")
        )

        return CpuInfo(
            model=make_field(model, source=source, collected_at=now),
            vendor=make_field(vendor, source=source, collected_at=now),
            architecture=make_field(arch, source=source, collected_at=now),
            physical_cores=make_field(physical_cores, source=source, collected_at=now),
            logical_cores=make_field(logical_cores, source=source, collected_at=now),
            threads_per_core=make_field(threads_per_core, source=source, collected_at=now),
            sockets=make_field(sockets, source=source, collected_at=now),
            base_frequency_mhz=make_field(base_mhz, unit="MHz", source=source, collected_at=now),
            max_frequency_mhz=make_field(max_mhz, unit="MHz", source=source, collected_at=now),
            current_frequency_mhz=make_field(cur_mhz, unit="MHz", source=source, collected_at=now),
            cache_l1d=make_field(kv.get("l1d cache"), source=source, collected_at=now),
            cache_l1i=make_field(kv.get("l1i cache"), source=source, collected_at=now),
            cache_l2=make_field(kv.get("l2 cache"), source=source, collected_at=now),
            cache_l3=make_field(kv.get("l3 cache"), source=source, collected_at=now),
            virtualization=make_field(kv.get("virtualization"), source=source, collected_at=now),
            collected_at=now,
            overall_status=overall_status,
        )
