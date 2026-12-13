"""Hardware inspection, caching, and scan orchestration service."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.models import HardwareCacheRecord, HardwareScanRecord
from app.hardware.capabilities_detector import CapabilitiesDetector
from app.hardware.cpu_detector import CpuDetector
from app.hardware.dmi_detector import DmiDetector
from app.hardware.gpu_detector import GpuDetector
from app.hardware.memory_detector import MemoryDetector
from app.hardware.os_detector import OsDetector
from app.hardware.storage_detector import StorageDetector
from app.schemas.api import ScanCategoryProgress, ScanHistoryItem, ScanStatusResponse
from app.schemas.hardware import (
    BiosInfo,
    CpuInfo,
    GpuInfo,
    HardwareCapabilities,
    MemorySummary,
    MemoryTopology,
    MotherboardInfo,
    OsInfo,
    StorageInfo,
    SystemOverview,
)
from app.tools.executor import SecureExecutor

SCAN_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("os", "Operating System"),
    ("cpu", "CPU & Cache"),
    ("memory_summary", "RAM Summary"),
    ("memory_topology", "RAM Slots & Capacity"),
    ("gpu", "GPU & Graphics"),
    ("storage", "Storage Drives"),
    ("motherboard", "Motherboard"),
    ("bios", "BIOS / Firmware"),
    ("capabilities", "Utilities & Permissions"),
)


from app.utils.time import as_utc as _as_utc


class HardwareService:
    """Coordinates hardware detectors, SQLite TTL cache, and scan state."""

    def __init__(
        self,
        executor: Optional[SecureExecutor] = None,
        cache_ttl_seconds: Optional[int] = None,
    ) -> None:
        settings = get_settings()
        self.executor = executor or SecureExecutor()
        self.cache_ttl_seconds = cache_ttl_seconds or settings.hardware_cache_ttl_seconds

        self.cpu_detector = CpuDetector(self.executor)
        self.memory_detector = MemoryDetector(self.executor)
        self.gpu_detector = GpuDetector(self.executor)
        self.storage_detector = StorageDetector(self.executor)
        self.dmi_detector = DmiDetector(self.executor)
        self.os_detector = OsDetector(self.executor)
        self.capabilities_detector = CapabilitiesDetector(self.executor)

        self._model_map: dict[str, tuple[type[BaseModel], Callable[[], BaseModel]]] = {
            "os": (OsInfo, self.os_detector.detect),
            "cpu": (CpuInfo, self.cpu_detector.detect),
            "memory_summary": (MemorySummary, self.memory_detector.detect_summary),
            "memory_topology": (MemoryTopology, self.memory_detector.detect_topology),
            "gpu": (GpuInfo, self.gpu_detector.detect),
            "storage": (StorageInfo, self.storage_detector.detect),
            "motherboard": (MotherboardInfo, self.dmi_detector.detect_motherboard),
            "bios": (BiosInfo, self.dmi_detector.detect_bios),
            "capabilities": (HardwareCapabilities, self.capabilities_detector.detect),
        }

    def get_category(
        self,
        category: str,
        session: Optional[Session] = None,
        *,
        refresh: bool = False,
    ) -> tuple[BaseModel, Optional[float]]:
        """Return category data and cache age in seconds (None if freshly collected)."""
        if category not in self._model_map:
            raise ValueError(f"Unknown hardware category: {category}")

        model_cls, detector_fn = self._model_map[category]

        if session is not None and not refresh:
            cached = session.get(HardwareCacheRecord, category)
            if cached is not None:
                collected_at = _as_utc(cached.collected_at)
                age = (datetime.now(timezone.utc) - collected_at).total_seconds()
                if age <= self.cache_ttl_seconds:
                    try:
                        return model_cls.model_validate_json(cached.payload_json), round(age, 1)
                    except Exception:
                        pass

        result = detector_fn()
        now = datetime.now(timezone.utc)
        if session is not None:
            self._upsert_cache(session, category, result, now)
        return result, None

    @staticmethod
    def _upsert_cache(
        session: Session,
        category: str,
        model: BaseModel,
        collected_at: datetime,
    ) -> None:
        payload = model.model_dump_json()
        existing = session.get(HardwareCacheRecord, category)
        if existing is None:
            session.add(
                HardwareCacheRecord(
                    category=category,
                    payload_json=payload,
                    collected_at=collected_at,
                )
            )
        else:
            existing.payload_json = payload
            existing.collected_at = collected_at
        session.flush()

    def get_system_overview(
        self,
        session: Optional[Session] = None,
        *,
        refresh: bool = False,
    ) -> SystemOverview:
        """Collect or load normalized SystemOverview across all categories."""
        results: dict[str, BaseModel] = {}
        ages: list[float] = []
        for cat, _ in SCAN_CATEGORIES:
            model, age = self.get_category(cat, session=session, refresh=refresh)
            results[cat] = model
            if age is not None:
                ages.append(age)

        max_age = max(ages) if ages else None
        is_stale = bool(max_age is not None and max_age > self.cache_ttl_seconds)

        return SystemOverview(
            os=results["os"],  # type: ignore[arg-type]
            cpu=results["cpu"],  # type: ignore[arg-type]
            memory_summary=results["memory_summary"],  # type: ignore[arg-type]
            memory_topology=results["memory_topology"],  # type: ignore[arg-type]
            gpu=results["gpu"],  # type: ignore[arg-type]
            storage=results["storage"],  # type: ignore[arg-type]
            motherboard=results["motherboard"],  # type: ignore[arg-type]
            bios=results["bios"],  # type: ignore[arg-type]
            capabilities=results["capabilities"],  # type: ignore[arg-type]
            collected_at=datetime.now(timezone.utc),
            is_stale=is_stale,
            cache_age_seconds=max_age,
        )

    def get_cached_last_scan_time(self, session: Session) -> Optional[datetime]:
        """Return timestamp of most recent completed scan or cache record."""
        latest_scan = (
            session.query(HardwareScanRecord)
            .filter(HardwareScanRecord.completed_at.isnot(None))
            .order_by(HardwareScanRecord.completed_at.desc())
            .first()
        )
        if latest_scan and latest_scan.completed_at:
            return _as_utc(latest_scan.completed_at)
        latest_cache = (
            session.query(HardwareCacheRecord)
            .order_by(HardwareCacheRecord.collected_at.desc())
            .first()
        )
        if latest_cache:
            return _as_utc(latest_cache.collected_at)
        return None

    def clear_cache(self, session: Session) -> int:
        """Delete cached hardware snapshots."""
        deleted = session.query(HardwareCacheRecord).delete()
        session.flush()
        return int(deleted)

    def create_scan_job(
        self,
        session: Session,
        categories: Optional[list[str]] = None,
    ) -> HardwareScanRecord:
        """Create a persistent hardware scan job record."""
        selected = categories or [cat for cat, _ in SCAN_CATEGORIES]
        selected_set = set(selected)
        progress_items = [
            ScanCategoryProgress(
                category=cat,
                label=label,
                status="pending",
            ).model_dump(mode="json")
            for cat, label in SCAN_CATEGORIES
            if cat in selected_set
        ]
        if not progress_items:
            raise ValueError("No valid scan categories requested.")

        scan = HardwareScanRecord(
            scan_id=str(uuid.uuid4()),
            status="pending",
            progress_percent=0,
            categories_json=json.dumps(progress_items),
            started_at=datetime.now(timezone.utc),
        )
        session.add(scan)
        session.commit()
        return scan

    def execute_scan_job(
        self,
        session: Session,
        scan_id: str,
        *,
        force_refresh: bool = True,
    ) -> ScanStatusResponse:
        """Execute each requested hardware category sequentially and persist real progress."""
        scan = session.get(HardwareScanRecord, scan_id)
        if scan is None:
            raise ValueError(f"Scan job not found: {scan_id}")

        raw_cats = json.loads(scan.categories_json)
        cat_items = [ScanCategoryProgress.model_validate(item) for item in raw_cats]
        total = len(cat_items)
        scan.status = "running"
        session.commit()

        partial_or_failed = False
        collected: dict[str, BaseModel] = {}

        for idx, item in enumerate(cat_items):
            item.status = "running"
            item.updated_at = datetime.now(timezone.utc)
            scan.categories_json = json.dumps([c.model_dump(mode="json") for c in cat_items])
            session.commit()

            try:
                model, _ = self.get_category(item.category, session=session, refresh=force_refresh)
                collected[item.category] = model
                overall = getattr(model, "overall_status", None)
                if overall == "unsupported":
                    item.status = "unsupported"
                    item.message = "Linux hardware utilities unsupported on current host OS."
                    partial_or_failed = True
                elif overall in ("unavailable", "permission_denied", "partial"):
                    item.status = "partial"
                    item.message = f"Completed with status: {overall}"
                    partial_or_failed = True
                elif overall == "error":
                    item.status = "failed"
                    item.message = "Parser or tool error occurred."
                    partial_or_failed = True
                else:
                    item.status = "completed"
                    item.message = "Verified"
            except Exception as exc:
                item.status = "failed"
                item.message = str(exc)
                partial_or_failed = True

            item.updated_at = datetime.now(timezone.utc)
            scan.progress_percent = int(((idx + 1) / total) * 100)
            scan.categories_json = json.dumps([c.model_dump(mode="json") for c in cat_items])
            session.commit()

        overview = self.get_system_overview(session=session, refresh=False)
        scan.result_json = overview.model_dump_json()
        scan.completed_at = datetime.now(timezone.utc)
        scan.status = "partial" if partial_or_failed else "completed"
        session.commit()

        return self.get_scan_status(session, scan_id)

    def get_scan_status(self, session: Session, scan_id: str) -> ScanStatusResponse:
        """Read current scan state from SQLite."""
        scan = session.get(HardwareScanRecord, scan_id)
        if scan is None:
            raise ValueError(f"Scan not found: {scan_id}")
        raw_cats = json.loads(scan.categories_json)
        cat_items = [ScanCategoryProgress.model_validate(item) for item in raw_cats]
        overview = (
            SystemOverview.model_validate_json(scan.result_json)
            if scan.result_json
            else None
        )
        return ScanStatusResponse(
            scan_id=scan.scan_id,
            status=scan.status,  # type: ignore[arg-type]
            progress_percent=scan.progress_percent,
            categories=cat_items,
            started_at=_as_utc(scan.started_at),
            completed_at=_as_utc(scan.completed_at) if scan.completed_at else None,
            error=scan.error,
            overview=overview,
        )

    def list_scan_history(self, session: Session, limit: int = 20) -> list[ScanHistoryItem]:
        """Return recent hardware scans for Diagnostics."""
        rows = (
            session.query(HardwareScanRecord)
            .order_by(HardwareScanRecord.started_at.desc())
            .limit(limit)
            .all()
        )
        return [
            ScanHistoryItem(
                scan_id=r.scan_id,
                status=r.status,
                progress_percent=r.progress_percent,
                started_at=_as_utc(r.started_at),
                completed_at=_as_utc(r.completed_at) if r.completed_at else None,
                error=r.error,
            )
            for r in rows
        ]
