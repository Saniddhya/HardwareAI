"""Extract verified facts and explicit limitations from normalized tool outputs."""

from __future__ import annotations

from typing import Any

from app.schemas.api import VerifiedFact


def _fmt_bytes(num_bytes: Any) -> str:
    if not isinstance(num_bytes, (int, float)):
        return str(num_bytes)
    gib = num_bytes / (1024**3)
    if gib >= 1:
        return f"{gib:.2f} GiB ({int(num_bytes):,} bytes)"
    mib = num_bytes / (1024**2)
    return f"{mib:.1f} MiB ({int(num_bytes):,} bytes)"


def _extract_field(
    category: str,
    label: str,
    field_dict: Any,
    facts: list[VerifiedFact],
    limitations: list[str],
    *,
    is_bytes: bool = False,
) -> None:
    if not isinstance(field_dict, dict):
        return
    status = str(field_dict.get("status", "unavailable"))
    source = str(field_dict.get("source", "unknown"))
    value = field_dict.get("value")
    unit = field_dict.get("unit")
    err = field_dict.get("error")

    if value is not None and status in ("verified", "partial"):
        if is_bytes:
            rendered = _fmt_bytes(value)
        elif unit:
            rendered = f"{value} {unit}"
        else:
            rendered = str(value)
        facts.append(
            VerifiedFact(
                category=category,
                label=label,
                value=rendered,
                source=source,
                status=status,
            )
        )
    else:
        reason = f" ({err})" if err else ""
        limitations.append(f"{category} — {label}: {status} [source: {source}]{reason}")


def extract_facts_and_limitations(
    tool_outputs: dict[str, dict[str, Any]],
) -> tuple[list[VerifiedFact], list[str]]:
    """Convert raw validated tool JSON dictionaries into grounded facts and limitations."""
    facts: list[VerifiedFact] = []
    limitations: list[str] = []

    # Unwrap get_system_overview into category sections so extraction is unified
    expanded: dict[str, dict[str, Any]] = {}
    for tool_name, data in tool_outputs.items():
        if tool_name == "get_system_overview" and isinstance(data, dict):
            for key, mapped in (
                ("cpu", "get_cpu_info"),
                ("memory_summary", "get_memory_summary"),
                ("memory_topology", "get_memory_topology"),
                ("gpu", "get_gpu_info"),
                ("storage", "get_storage_info"),
                ("motherboard", "get_motherboard_info"),
                ("bios", "get_bios_info"),
                ("os", "get_os_info"),
                ("capabilities", "get_hardware_capabilities"),
            ):
                if key in data and isinstance(data[key], dict):
                    expanded[mapped] = data[key]
        else:
            expanded[tool_name] = data

    if "get_cpu_info" in expanded:
        cpu = expanded["get_cpu_info"]
        _extract_field("CPU", "Model", cpu.get("model"), facts, limitations)
        _extract_field("CPU", "Vendor", cpu.get("vendor"), facts, limitations)
        _extract_field("CPU", "Architecture", cpu.get("architecture"), facts, limitations)
        _extract_field("CPU", "Physical Cores", cpu.get("physical_cores"), facts, limitations)
        _extract_field("CPU", "Logical Cores", cpu.get("logical_cores"), facts, limitations)
        _extract_field("CPU", "Max Frequency", cpu.get("max_frequency_mhz"), facts, limitations)
        _extract_field("CPU", "L3 Cache", cpu.get("cache_l3"), facts, limitations)

    if "get_memory_summary" in expanded:
        mem = expanded["get_memory_summary"]
        _extract_field("RAM (OS)", "Total Installed RAM", mem.get("total_bytes"), facts, limitations, is_bytes=True)
        _extract_field("RAM (OS)", "Currently Available Operating Memory", mem.get("available_bytes"), facts, limitations, is_bytes=True)
        _extract_field("RAM (OS)", "Used Memory", mem.get("used_bytes"), facts, limitations, is_bytes=True)
        _extract_field("RAM (OS)", "Swap Total", mem.get("swap_total_bytes"), facts, limitations, is_bytes=True)

    if "get_memory_topology" in expanded:
        topo = expanded["get_memory_topology"]
        _extract_field("RAM (Physical)", "Total Physical Slots", topo.get("total_slots"), facts, limitations)
        _extract_field("RAM (Physical)", "Occupied Slots", topo.get("occupied_slots"), facts, limitations)
        _extract_field("RAM (Physical)", "Available Empty Slots", topo.get("available_slots"), facts, limitations)
        _extract_field("RAM (Physical)", "Motherboard Max Supported RAM", topo.get("max_capacity_bytes"), facts, limitations, is_bytes=True)
        _extract_field("RAM (Physical)", "Upgradeable", topo.get("upgradeable"), facts, limitations)
        _extract_field("RAM (Physical)", "Upgrade Assessment", topo.get("upgrade_notes"), facts, limitations)
        for idx, mod in enumerate(topo.get("modules") or []):
            loc = (mod.get("locator") or {}).get("value") or f"Slot {idx + 1}"
            if mod.get("populated"):
                cap = (mod.get("capacity_bytes") or {}).get("value")
                mtype = (mod.get("memory_type") or {}).get("value") or "Unknown type"
                speed = (mod.get("speed_mts") or {}).get("value")
                ff = (mod.get("form_factor") or {}).get("value") or "Unknown form factor"
                speed_str = f"{speed} MT/s" if speed else "speed unavailable"
                facts.append(
                    VerifiedFact(
                        category="RAM Module",
                        label=str(loc),
                        value=f"{_fmt_bytes(cap)} | {mtype} | {ff} | {speed_str}",
                        source=str((mod.get("capacity_bytes") or {}).get("source", "dmidecode")),
                        status="verified",
                    )
                )
            else:
                facts.append(
                    VerifiedFact(
                        category="RAM Module",
                        label=str(loc),
                        value="Empty / Unpopulated",
                        source=str((mod.get("locator") or {}).get("source", "dmidecode")),
                        status="verified",
                    )
                )

    if "get_gpu_info" in expanded:
        gpu = expanded["get_gpu_info"]
        _extract_field("GPU", "Detected GPU Count", gpu.get("total_gpus"), facts, limitations)
        for dev in gpu.get("devices") or []:
            idx = dev.get("index", 0)
            prefix = f"GPU #{idx}"
            _extract_field(prefix, "Model", dev.get("name"), facts, limitations)
            _extract_field(prefix, "Vendor", dev.get("vendor"), facts, limitations)
            _extract_field(prefix, "Type (Integrated/Discrete)", dev.get("classification"), facts, limitations)
            _extract_field(prefix, "Dedicated VRAM", dev.get("vram_total_mb"), facts, limitations)
            _extract_field(prefix, "Kernel Driver", dev.get("driver"), facts, limitations)
            _extract_field(prefix, "Driver Version", dev.get("driver_version"), facts, limitations)

    if "get_storage_info" in expanded:
        st = expanded["get_storage_info"]
        _extract_field("Storage", "Physical Drive Count", st.get("device_count"), facts, limitations)
        _extract_field("Storage", "Total Raw Capacity", st.get("total_capacity_bytes"), facts, limitations, is_bytes=True)
        for dev in st.get("devices") or []:
            dname = (dev.get("name") or {}).get("value") or "disk"
            dmodel = (dev.get("model") or {}).get("value") or "Unknown model"
            dtype = (dev.get("device_type") or {}).get("value") or "unknown"
            iface = (dev.get("interface") or {}).get("value") or "unknown interface"
            cap = (dev.get("capacity_bytes") or {}).get("value")
            mounts = ", ".join(dev.get("mount_points") or []) or "none mounted"
            facts.append(
                VerifiedFact(
                    category="Storage Drive",
                    label=str(dname),
                    value=f"{dmodel} | {dtype.upper()} ({iface}) | {_fmt_bytes(cap)} | Mounts: {mounts}",
                    source=str((dev.get("name") or {}).get("source", "lsblk -J")),
                    status="verified",
                )
            )

    if "get_motherboard_info" in expanded:
        mb = expanded["get_motherboard_info"]
        _extract_field("Motherboard", "Manufacturer", mb.get("manufacturer"), facts, limitations)
        _extract_field("Motherboard", "Product Model", mb.get("product_name"), facts, limitations)
        _extract_field("Motherboard", "Board Version", mb.get("version"), facts, limitations)
        _extract_field("Motherboard", "System Model", mb.get("system_product"), facts, limitations)

    if "get_bios_info" in expanded:
        bios = expanded["get_bios_info"]
        _extract_field("BIOS", "Vendor", bios.get("vendor"), facts, limitations)
        _extract_field("BIOS", "Version", bios.get("version"), facts, limitations)
        _extract_field("BIOS", "Release Date", bios.get("release_date"), facts, limitations)
        _extract_field("BIOS", "UEFI Boot", bios.get("uefi_boot"), facts, limitations)

    if "get_os_info" in expanded:
        os_info = expanded["get_os_info"]
        _extract_field("OS", "Distribution", os_info.get("distro_name"), facts, limitations)
        _extract_field("OS", "Version", os_info.get("distro_version"), facts, limitations)
        _extract_field("OS", "Kernel", os_info.get("kernel_release"), facts, limitations)
        _extract_field("OS", "Architecture", os_info.get("architecture"), facts, limitations)
        _extract_field("OS", "Hostname", os_info.get("hostname"), facts, limitations)

    if "get_hardware_capabilities" in expanded:
        caps = expanded["get_hardware_capabilities"]
        missing = caps.get("missing_utilities") or []
        issues = caps.get("permission_issues") or []
        if missing:
            limitations.append(f"Missing Linux utilities: {', '.join(missing)}")
        for issue in issues:
            limitations.append(str(issue))
        facts.append(
            VerifiedFact(
                category="Capabilities",
                label="Platform Support",
                value=f"OS={caps.get('platform_system')}, linux_supported={caps.get('os_supported')}, root={caps.get('root_privileges')}",
                source="CapabilitiesDetector",
                status="verified",
            )
        )

    # Deduplicate limitations while preserving order
    seen_lim: set[str] = set()
    unique_limitations: list[str] = []
    for item in limitations:
        if item not in seen_lim:
            seen_lim.add(item)
            unique_limitations.append(item)

    return facts, unique_limitations
