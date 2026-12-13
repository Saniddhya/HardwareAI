"""Deterministic intent classification and approved tool planning."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class IntentPlan:
    intent: str
    tools: tuple[str, ...]
    needs_fresh_scan: bool = False


class IntentDetector:
    """Rule-based intent router with multi-turn follow-up context awareness."""

    @staticmethod
    def detect(
        user_message: str,
        history: Sequence[dict[str, str]] = (),
    ) -> IntentPlan:
        text = user_message.strip().lower()
        refresh = bool(
            re.search(r"\b(rescan|refresh|re-check|recheck|scan again|latest|current)\b", text)
        )

        # Full specification analysis
        if any(
            kw in text
            for kw in (
                "complete laptop",
                "full spec",
                "all spec",
                "entire system",
                "analyze my",
                "system overview",
                "everything about my",
                "hardware summary",
            )
        ):
            return IntentPlan(
                intent="full_system_analysis",
                tools=("get_system_overview",),
                needs_fresh_scan=refresh,
            )

        # Missing / unavailable / permission diagnostics
        if any(
            kw in text
            for kw in (
                "unavailable",
                "missing",
                "permission",
                "cannot detect",
                "not available",
                "capabilities",
                "diagnostics",
                "dmidecode",
            )
        ):
            return IntentPlan(
                intent="hardware_diagnostics",
                tools=("get_hardware_capabilities", "get_system_overview"),
                needs_fresh_scan=refresh,
            )

        # RAM upgrade / slots / max capacity
        if any(
            kw in text
            for kw in (
                "upgrade my ram",
                "upgrade ram",
                "ram upgrade",
                "upgrade memory",
                "memory upgrade",
                "ram slot",
                "memory slot",
                "dimm",
                "maximum ram",
                "max ram",
                "maximum supported ram",
                "max supported memory",
                "sodimm",
            )
        ):
            return IntentPlan(
                intent="ram_upgrade",
                tools=("get_memory_topology", "get_memory_summary", "get_motherboard_info"),
                needs_fresh_scan=refresh,
            )

        # General RAM usage / installed amount
        if re.search(r"\b(ram|memory)\b", text):
            return IntentPlan(
                intent="ram_summary",
                tools=("get_memory_summary", "get_memory_topology"),
                needs_fresh_scan=refresh,
            )

        # Storage / SSD upgrade
        if any(
            kw in text
            for kw in (
                "upgrade my ssd",
                "upgrade ssd",
                "upgrade storage",
                "add ssd",
                "second ssd",
                "nvme slot",
            )
        ):
            return IntentPlan(
                intent="storage_upgrade",
                tools=("get_storage_info", "get_motherboard_info"),
                needs_fresh_scan=refresh,
            )

        # Storage capacity / disks
        if any(
            kw in text
            for kw in (
                "storage",
                "ssd",
                "hdd",
                "nvme",
                "disk",
                "drive",
                "partition",
                "mount",
            )
        ):
            return IntentPlan(
                intent="storage_query",
                tools=("get_storage_info",),
                needs_fresh_scan=refresh,
            )

        # GPU
        if any(
            kw in text
            for kw in (
                "gpu",
                "graphics",
                "vram",
                "nvidia",
                "amd",
                "radeon",
                "integrated",
                "dedicated",
                "discrete",
                "video card",
            )
        ):
            return IntentPlan(
                intent="gpu_query",
                tools=("get_gpu_info",),
                needs_fresh_scan=refresh,
            )

        # CPU
        if any(
            kw in text
            for kw in (
                "cpu",
                "processor",
                "core",
                "cores",
                "thread",
                "cache",
                "clock",
                "ghz",
                "mhz",
                "intel",
                "ryzen",
            )
        ):
            return IntentPlan(
                intent="cpu_query",
                tools=("get_cpu_info",),
                needs_fresh_scan=refresh,
            )

        # Motherboard / BIOS
        if any(
            kw in text
            for kw in (
                "motherboard",
                "mainboard",
                "baseboard",
                "bios",
                "uefi",
                "firmware",
                "laptop model",
                "manufacturer",
            )
        ):
            return IntentPlan(
                intent="motherboard_bios",
                tools=("get_motherboard_info", "get_bios_info"),
                needs_fresh_scan=refresh,
            )

        # OS / Distro / Kernel
        if any(
            kw in text
            for kw in (
                "distro",
                "distribution",
                "ubuntu",
                "fedora",
                "debian",
                "arch",
                "linux",
                "kernel",
                "operating system",
                "os ",
                "uptime",
                "hostname",
            )
        ):
            return IntentPlan(
                intent="os_query",
                tools=("get_os_info",),
                needs_fresh_scan=refresh,
            )

        # Multi-turn follow-up resolution (e.g. "Can I upgrade it?", "How fast is it?", "What about slots?")
        if history and any(
            kw in text
            for kw in ("upgrade it", "replace it", "it ", "that", "more details", "what about", "expand")
        ):
            recent_text = " ".join(m.get("content", "").lower() for m in history[-4:])
            if any(k in recent_text for k in ("ram", "memory", "dimm", "gb")):
                return IntentPlan(
                    intent="ram_upgrade_followup",
                    tools=("get_memory_topology", "get_memory_summary", "get_motherboard_info"),
                    needs_fresh_scan=refresh,
                )
            if any(k in recent_text for k in ("ssd", "storage", "nvme", "disk", "drive")):
                return IntentPlan(
                    intent="storage_upgrade_followup",
                    tools=("get_storage_info", "get_motherboard_info"),
                    needs_fresh_scan=refresh,
                )
            if any(k in recent_text for k in ("gpu", "graphics", "vram", "nvidia")):
                return IntentPlan(
                    intent="gpu_followup",
                    tools=("get_gpu_info",),
                    needs_fresh_scan=refresh,
                )
            if any(k in recent_text for k in ("cpu", "processor", "core")):
                return IntentPlan(
                    intent="cpu_followup",
                    tools=("get_cpu_info",),
                    needs_fresh_scan=refresh,
                )

        # Safe default: fetch overview so LLM can answer any hardware question grounded
        return IntentPlan(
            intent="general_hardware_query",
            tools=("get_system_overview",),
            needs_fresh_scan=refresh,
        )
