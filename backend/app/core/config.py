"""Core application configuration with offline-first validation."""

from __future__ import annotations

import os
from ipaddress import ip_address
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
_APP_DATA_HOME = Path.home() / ".local" / "share" / "hardwareai"
_DEVELOPMENT_DATA_DIR = PROJECT_ROOT / "data"
_DEVELOPMENT_LOGS_DIR = PROJECT_ROOT / "logs"
_DEFAULT_DATA_HOME = _APP_DATA_HOME if os.name == "posix" else _DEVELOPMENT_DATA_DIR
_DEFAULT_LOG_HOME = (
    Path.home() / ".local" / "state" / "hardwareai"
    if os.name == "posix"
    else _DEVELOPMENT_LOGS_DIR
)
DEFAULT_DATA_DIR = Path(os.environ.get("HARDWAREAI_DATA_DIR", _DEFAULT_DATA_HOME))
DEFAULT_LOGS_DIR = Path(
    os.environ.get("HARDWAREAI_LOGS_DIR", _DEFAULT_LOG_HOME)
)


def is_local_url(url: str) -> bool:
    """Return True if URL points to loopback/localhost only."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return False
    host = (parsed.hostname or "").strip().lower()
    if host in {"localhost", "127.0.0.1", "::1"}:
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


class Settings(BaseSettings):
    """Application settings loaded from environment variables or defaults."""

    model_config = SettingsConfigDict(
        env_prefix="HARDWAREAI_",
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "HardwareAI"
    app_version: str = "1.0.0"
    host: str = "127.0.0.1"
    port: int = 8000

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:7b-instruct"
    ollama_timeout_seconds: float = Field(default=60.0, ge=1.0, le=300.0)

    database_url: str = f"sqlite:///{(DEFAULT_DATA_DIR / 'hardware_ai.db').as_posix()}"
    data_dir: Path = DEFAULT_DATA_DIR
    logs_dir: Path = DEFAULT_LOGS_DIR

    hardware_cache_ttl_seconds: int = Field(default=300, ge=10, le=86400)
    command_timeout_seconds: float = Field(default=5.0, ge=0.5, le=30.0)
    max_command_output_bytes: int = Field(default=1_048_576, ge=4096, le=10_485_760)
    max_tool_iterations: int = Field(default=4, ge=1, le=8)

    allow_sudo_dmidecode: bool = False
    offline_strict: bool = True
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    )

    @field_validator("ollama_base_url")
    @classmethod
    def validate_ollama_url(cls, value: str, info) -> str:
        """Reject non-local URLs when offline_strict is enabled."""
        cleaned = value.rstrip("/")
        # During validation offline_strict may not yet be in data if ordered later,
        # so enforce local loopback URL unless explicitly disabled after load.
        parsed = urlparse(cleaned)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Invalid Ollama URL format.")
        return cleaned

    def ensure_local_only(self) -> None:
        """Enforce strict offline-first URL policy."""
        if self.offline_strict and not is_local_url(self.ollama_base_url):
            raise ValueError(
                f"Offline-strict mode forbids non-local Ollama endpoint: {self.ollama_base_url}"
            )

    def ensure_directories(self) -> None:
        """Create required local runtime directories."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)


_settings_instance: Optional[Settings] = None


def get_settings() -> Settings:
    """Return cached Settings instance."""
    global _settings_instance
    if _settings_instance is None:
        settings = Settings()
        settings.ensure_local_only()
        settings.ensure_directories()
        _settings_instance = settings
    return _settings_instance


def reset_settings_cache() -> None:
    """Reset settings cache (used in tests or after settings update)."""
    global _settings_instance
    _settings_instance = None
