"""Storage detector using lsblk JSON."""

from __future__ import annotations

from app.parsers.storage_parser import StorageParser
from app.schemas.hardware import StorageInfo, make_field, utc_now
from app.tools.executor import SecureExecutor


class StorageDetector:
    """Detect physical block storage devices (SSD, HDD, NVMe, eMMC)."""

    def __init__(self, executor: SecureExecutor) -> None:
        self.executor = executor

    def detect(self) -> StorageInfo:
        res = self.executor.run_command("lsblk_json")
        if res.status == "ok" and res.stdout.strip():
            try:
                return StorageParser.parse_lsblk_json(res.stdout)
            except Exception as exc:
                now = utc_now()
                return StorageInfo(
                    devices=[],
                    total_capacity_bytes=make_field(
                        None,
                        unit="bytes",
                        source="lsblk -J",
                        status="error",
                        collected_at=now,
                        error=f"Malformed lsblk JSON: {exc}",
                    ),
                    device_count=make_field(
                        None,
                        source="lsblk -J",
                        status="error",
                        collected_at=now,
                        error=f"Malformed lsblk JSON: {exc}",
                    ),
                    collected_at=now,
                    overall_status="error",
                )

        now = utc_now()
        status = "unsupported" if res.status == "unsupported" else "unavailable"
        return StorageInfo(
            devices=[],
            total_capacity_bytes=make_field(
                None,
                unit="bytes",
                source="lsblk -J",
                status=status,
                collected_at=now,
                error=res.error,
            ),
            device_count=make_field(
                None,
                source="lsblk -J",
                status=status,
                collected_at=now,
                error=res.error,
            ),
            collected_at=now,
            overall_status=status,
        )
