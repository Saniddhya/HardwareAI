"""Integration tests against real Linux hardware tools when running on Linux."""

from __future__ import annotations

import platform
import shutil

import pytest

from app.services.hardware_service import HardwareService
from app.tools.executor import SecureExecutor

IS_LINUX = platform.system() == "Linux"


@pytest.mark.skipif(not IS_LINUX, reason="Live Linux hardware integration tests require a Linux host.")
def test_live_linux_hardware_detection(temp_db_env):
    hw_service = HardwareService(executor=SecureExecutor())
    overview = hw_service.get_system_overview(refresh=True)

    assert overview.os.platform_system.value == "Linux"
    assert overview.os.distro_name.status in ("verified", "partial")
    assert overview.memory_summary.total_bytes.value is not None
    assert overview.memory_summary.total_bytes.value > 0

    if shutil.which("lscpu"):
        assert overview.cpu.logical_cores.value is not None
    if shutil.which("lsblk"):
        assert overview.storage.overall_status in ("verified", "unavailable")
