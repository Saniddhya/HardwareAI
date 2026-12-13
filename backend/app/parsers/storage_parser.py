"""Storage parser using structured `lsblk -J` output."""

from __future__ import annotations

import json
from typing import Any, Literal, Optional

from app.schemas.hardware import (
    StorageDevice,
    StorageInfo,
    StoragePartition,
    make_field,
    utc_now,
)


def _to_bool(val: Any) -> Optional[bool]:
    if isinstance(val, bool):
        return val
    if val in (1, "1", "true", "True"):
        return True
    if val in (0, "0", "false", "False"):
        return False
    return None


def _to_int(val: Any) -> Optional[int]:
    if val is None:
        return None
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def _collect_partitions(node: dict[str, Any]) -> tuple[list[StoragePartition], list[str], list[str]]:
    """Recursively collect child partitions/LVs, mount points, and filesystems."""
    partitions: list[StoragePartition] = []
    mounts: list[str] = []
    filesystems: list[str] = []

    def _walk(item: dict[str, Any], is_root: bool) -> None:
        raw_mounts = item.get("mountpoints") or []
        if not raw_mounts and item.get("mountpoint"):
            raw_mounts = [item.get("mountpoint")]
        item_mounts = [str(m) for m in raw_mounts if m]
        fstype = item.get("fstype")

        for m in item_mounts:
            if m not in mounts:
                mounts.append(m)
        if fstype and str(fstype) not in filesystems:
            filesystems.append(str(fstype))

        if not is_root:
            partitions.append(
                StoragePartition(
                    name=str(item.get("name", "")),
                    path=item.get("path"),
                    size_bytes=_to_int(item.get("size")),
                    filesystem=str(fstype) if fstype else None,
                    mount_points=item_mounts,
                )
            )

        for child in item.get("children") or []:
            if isinstance(child, dict):
                _walk(child, False)

    _walk(node, True)
    return partitions, mounts, filesystems


def _classify_drive(
    name: str,
    transport: Optional[str],
    rotational: Optional[bool],
) -> Literal["nvme", "ssd", "hdd", "emmc", "unknown"]:
    lower_name = name.lower()
    lower_tran = (transport or "").lower()
    if lower_tran == "nvme" or lower_name.startswith("nvme"):
        return "nvme"
    if lower_name.startswith("mmcblk"):
        return "emmc"
    if rotational is True:
        return "hdd"
    if rotational is False:
        return "ssd"
    return "unknown"


class StorageParser:
    """Parse `lsblk -J -b ...` into normalized StorageInfo."""

    @staticmethod
    def parse_lsblk_json(raw_json: str, source: str = "lsblk -J") -> StorageInfo:
        data = json.loads(raw_json)
        blockdevices = data.get("blockdevices")
        if not isinstance(blockdevices, list):
            raise ValueError("Malformed lsblk JSON: missing 'blockdevices' list.")

        now = utc_now()
        devices: list[StorageDevice] = []
        total_capacity = 0

        for item in blockdevices:
            if not isinstance(item, dict):
                continue
            dev_type = str(item.get("type") or "").lower()
            name = str(item.get("name") or "")
            # Ignore virtual loop/ram/zram/rom devices for physical storage summary
            if dev_type not in {"disk"}:
                continue
            if name.startswith(("loop", "ram", "zram", "sr")):
                continue

            capacity = _to_int(item.get("size"))
            if capacity is not None:
                total_capacity += capacity

            rotational = _to_bool(item.get("rota"))
            removable = _to_bool(item.get("rm"))
            transport = item.get("tran")
            model = item.get("model")
            if isinstance(model, str):
                model = model.strip() or None

            partitions, mounts, filesystems = _collect_partitions(item)
            drive_kind = _classify_drive(name, transport, rotational)
            fs_summary = ", ".join(filesystems) if filesystems else None

            devices.append(
                StorageDevice(
                    name=make_field(name or None, source=source, collected_at=now),
                    path=make_field(item.get("path") or (f"/dev/{name}" if name else None), source=source, collected_at=now),
                    model=make_field(model, source=source, collected_at=now),
                    capacity_bytes=make_field(capacity, unit="bytes", source=source, collected_at=now),
                    device_type=make_field(
                        drive_kind,
                        source=source,
                        status="verified" if drive_kind != "unknown" else "partial",
                        collected_at=now,
                    ),
                    interface=make_field(
                        str(transport).upper() if transport else ("NVMe/PCIe" if drive_kind == "nvme" else None),
                        source=source,
                        collected_at=now,
                    ),
                    rotational=make_field(rotational, source=source, collected_at=now),
                    removable=make_field(removable, source=source, collected_at=now),
                    filesystem=make_field(fs_summary, source=source, collected_at=now),
                    mount_points=mounts,
                    partitions=partitions,
                )
            )

        return StorageInfo(
            devices=devices,
            total_capacity_bytes=make_field(
                total_capacity if devices else None,
                unit="bytes",
                source=source,
                collected_at=now,
            ),
            device_count=make_field(len(devices), source=source, collected_at=now),
            collected_at=now,
            overall_status="verified" if devices else "unavailable",
        )
