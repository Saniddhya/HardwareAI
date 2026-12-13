"""GPU parsers for lspci and nvidia-smi outputs."""

from __future__ import annotations

import re
from typing import Literal, Optional

from app.schemas.hardware import GpuDevice, GpuInfo, make_field, utc_now

GPU_CLASSES = {"vga compatible controller", "3d controller", "display controller"}


def _classify_gpu(
    pci_class: str,
    vendor: Optional[str],
    name: Optional[str],
    driver: Optional[str],
) -> Literal["integrated", "discrete", "unknown"]:
    """Classify integrated vs discrete conservatively from verified PCI/vendor evidence."""
    lower_class = pci_class.lower()
    lower_vendor = (vendor or "").lower()
    lower_name = (name or "").lower()
    lower_driver = (driver or "").lower()

    if "3d controller" in lower_class:
        return "discrete"
    if "nvidia" in lower_vendor or "nvidia" in lower_name or lower_driver == "nvidia":
        return "discrete"
    if "intel" in lower_vendor and (
        "uhd" in lower_name
        or "iris" in lower_name
        or "hd graphics" in lower_name
        or "integrated" in lower_name
        or lower_driver == "i915"
        or lower_driver == "xe"
    ):
        return "integrated"
    if "amd" in lower_vendor or "ati" in lower_vendor:
        if any(tag in lower_name for tag in ("radeon graphics", "cezanne", "renoir", "phoenix", "rembrandt", "picasso", "vega 8", "vega 7", "apu")):
            return "integrated"
        if any(tag in lower_name for tag in ("rx ", "radeon pro", "firepro")):
            return "discrete"
    return "unknown"


class GpuParser:
    """Parse GPU devices from `lspci -vmm -nn`, `lspci -nnk`, and `nvidia-smi`."""

    @staticmethod
    def parse_lspci_vmm(raw_text: str, source: str = "lspci -vmm -nn") -> list[dict[str, str]]:
        """Parse machine-readable `lspci -vmm -nn` blocks for display/GPU controllers."""
        blocks = [b.strip() for b in re.split(r"\n\s*\n", raw_text.strip()) if b.strip()]
        gpus: list[dict[str, str]] = []
        for block in blocks:
            kv: dict[str, str] = {}
            for line in block.splitlines():
                if ":" not in line:
                    continue
                k, v = line.split(":", 1)
                kv[k.strip().lower()] = v.strip()
            cls_val = kv.get("class", "").lower()
            if any(gpu_cls in cls_val for gpu_cls in GPU_CLASSES):
                gpus.append(kv)
        return gpus

    @staticmethod
    def parse_lspci_nnk_drivers(raw_text: str) -> dict[str, str]:
        """Extract PCI slot -> kernel driver in use mapping from `lspci -nnk`."""
        slot_drivers: dict[str, str] = {}
        current_slot: Optional[str] = None
        for line in raw_text.splitlines():
            slot_match = re.match(r"^([0-9a-fA-F]{2,4}:[0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-9a-fA-F])\s+", line)
            if slot_match:
                current_slot = slot_match.group(1)
            elif current_slot and "Kernel driver in use:" in line:
                _, drv = line.split(":", 1)
                slot_drivers[current_slot] = drv.strip()
        return slot_drivers

    @staticmethod
    def parse_nvidia_smi(raw_text: str) -> list[dict[str, str]]:
        """Parse `nvidia-smi --query-gpu=... --format=csv,noheader,nounits` output."""
        rows: list[dict[str, str]] = []
        for line in raw_text.splitlines():
            line = line.strip()
            if not line:
                continue
            parts = [p.strip() for p in line.split(",")]
            if len(parts) < 6:
                continue
            rows.append(
                {
                    "index": parts[0],
                    "name": parts[1],
                    "driver_version": parts[2],
                    "memory_total_mb": parts[3],
                    "temperature_c": parts[4],
                    "pci_bus_id": parts[5],
                }
            )
        return rows

    @staticmethod
    def build_gpu_info(
        lspci_vmm_text: Optional[str] = None,
        lspci_nnk_text: Optional[str] = None,
        nvidia_smi_text: Optional[str] = None,
    ) -> GpuInfo:
        """Combine lspci and nvidia-smi evidence without ever inventing VRAM."""
        now = utc_now()
        pci_records = GpuParser.parse_lspci_vmm(lspci_vmm_text) if lspci_vmm_text else []
        driver_map = GpuParser.parse_lspci_nnk_drivers(lspci_nnk_text) if lspci_nnk_text else {}
        nvidia_rows = GpuParser.parse_nvidia_smi(nvidia_smi_text) if nvidia_smi_text else []

        def _norm_bus(bus: str) -> str:
            # nvidia-smi outputs 00000000:01:00.0 while lspci uses 01:00.0 or 0000:01:00.0
            parts = bus.strip().lower().split(":")
            if len(parts) == 3:
                return f"{parts[1]}:{parts[2]}"
            return bus.strip().lower()

        nvidia_by_bus = {_norm_bus(r["pci_bus_id"]): r for r in nvidia_rows}
        devices: list[GpuDevice] = []
        matched_nv_buses: set[str] = set()

        for idx, rec in enumerate(pci_records):
            slot = rec.get("slot")
            vendor_raw = rec.get("vendor")
            device_raw = rec.get("device")
            cls_raw = rec.get("class", "")

            # Strip trailing [xxxx] PCI IDs for cleaner display while keeping pci_id separately
            pci_id_match = re.search(r"\[([0-9a-fA-F]{4})\]$", device_raw or "")
            vendor_id_match = re.search(r"\[([0-9a-fA-F]{4})\]$", vendor_raw or "")
            pci_id = (
                f"{vendor_id_match.group(1)}:{pci_id_match.group(1)}"
                if vendor_id_match and pci_id_match
                else None
            )
            vendor_clean = re.sub(r"\s*\[[0-9a-fA-F]{4}\]$", "", vendor_raw or "").strip() or None
            device_clean = re.sub(r"\s*\[[0-9a-fA-F]{4}\]$", "", device_raw or "").strip() or None

            driver = driver_map.get(slot or "") if slot else None
            nv = nvidia_by_bus.get(_norm_bus(slot)) if slot else None
            if nv:
                matched_nv_buses.add(_norm_bus(slot or ""))

            vram_mb: Optional[int] = None
            vram_source = "lspci -vmm -nn"
            vram_status: Literal["verified", "unavailable"] = "unavailable"
            driver_version: Optional[str] = None
            temp_c: Optional[float] = None

            if nv:
                if nv["memory_total_mb"].isdigit():
                    vram_mb = int(nv["memory_total_mb"])
                    vram_source = "nvidia-smi"
                    vram_status = "verified"
                driver_version = nv["driver_version"] or None
                try:
                    temp_c = float(nv["temperature_c"])
                except ValueError:
                    temp_c = None

            classification = _classify_gpu(cls_raw, vendor_clean, device_clean, driver)

            devices.append(
                GpuDevice(
                    index=idx,
                    name=make_field(
                        nv["name"] if nv and nv.get("name") else device_clean,
                        source="nvidia-smi" if nv and nv.get("name") else "lspci -vmm -nn",
                        collected_at=now,
                    ),
                    vendor=make_field(vendor_clean, source="lspci -vmm -nn", collected_at=now),
                    pci_slot=make_field(slot, source="lspci -vmm -nn", collected_at=now),
                    pci_id=make_field(pci_id, source="lspci -vmm -nn", collected_at=now),
                    classification=make_field(
                        classification,
                        source="lspci -vmm -nn",
                        status="verified" if classification != "unknown" else "partial",
                        collected_at=now,
                    ),
                    vram_total_mb=make_field(
                        vram_mb,
                        unit="MB",
                        source=vram_source,
                        status=vram_status,
                        collected_at=now,
                        error=None if vram_status == "verified" else "Dedicated VRAM size not exposed by lspci; requires vendor telemetry (e.g. nvidia-smi).",
                    ),
                    driver=make_field(driver, source="lspci -nnk", collected_at=now),
                    driver_version=make_field(driver_version, source="nvidia-smi", collected_at=now),
                    temperature_c=make_field(temp_c, unit="C", source="nvidia-smi", collected_at=now),
                )
            )

        # If lspci was missing but nvidia-smi succeeded, still report NVIDIA GPUs
        for row in nvidia_rows:
            bus_norm = _norm_bus(row["pci_bus_id"])
            if bus_norm in matched_nv_buses:
                continue
            vram_mb = int(row["memory_total_mb"]) if row["memory_total_mb"].isdigit() else None
            try:
                temp_c = float(row["temperature_c"])
            except ValueError:
                temp_c = None
            devices.append(
                GpuDevice(
                    index=len(devices),
                    name=make_field(row["name"], source="nvidia-smi", collected_at=now),
                    vendor=make_field("NVIDIA Corporation", source="nvidia-smi", collected_at=now),
                    pci_slot=make_field(row["pci_bus_id"], source="nvidia-smi", collected_at=now),
                    pci_id=make_field(None, source="nvidia-smi", status="unavailable", collected_at=now),
                    classification=make_field("discrete", source="nvidia-smi", collected_at=now),
                    vram_total_mb=make_field(vram_mb, unit="MB", source="nvidia-smi", collected_at=now),
                    driver=make_field("nvidia", source="nvidia-smi", collected_at=now),
                    driver_version=make_field(row["driver_version"] or None, source="nvidia-smi", collected_at=now),
                    temperature_c=make_field(temp_c, unit="C", source="nvidia-smi", collected_at=now),
                )
            )

        overall = "verified" if devices else "unavailable"
        return GpuInfo(
            devices=devices,
            total_gpus=make_field(
                len(devices) if (lspci_vmm_text is not None or nvidia_smi_text is not None) else None,
                source="lspci/nvidia-smi",
                collected_at=now,
            ),
            collected_at=now,
            overall_status=overall,
        )
