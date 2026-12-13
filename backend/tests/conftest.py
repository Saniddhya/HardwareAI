"""Pytest fixtures for HardwareAI backend tests."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import reset_settings_cache  # noqa: E402
from app.database.session import init_db, reset_db_engine  # noqa: E402


@pytest.fixture()
def temp_db_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Isolate SQLite DB, data dir, and logs dir in a temporary directory."""
    db_file = tmp_path / "test_hardware_ai.db"
    data_dir = tmp_path / "data"
    logs_dir = tmp_path / "logs"
    monkeypatch.setenv("HARDWAREAI_DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("HARDWAREAI_DATA_DIR", str(data_dir))
    monkeypatch.setenv("HARDWAREAI_LOGS_DIR", str(logs_dir))
    monkeypatch.setenv("HARDWAREAI_OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    monkeypatch.setenv("HARDWAREAI_OLLAMA_MODEL", "qwen2.5:7b-instruct")

    reset_settings_cache()
    reset_db_engine()
    init_db()
    yield tmp_path
    reset_db_engine()
    reset_settings_cache()
