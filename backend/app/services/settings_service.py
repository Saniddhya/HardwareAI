"""Runtime settings persistence and offline policy validation."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.agents.ollama_client import OllamaClient
from app.core.config import get_settings, is_local_url
from app.database.models import AppSettingRecord
from app.schemas.api import SettingsPayload, SettingsUpdateRequest


class SettingsService:
    """Manage user-configurable local application settings in SQLite."""

    CONFIG_KEYS = (
        "ollama_base_url",
        "ollama_model",
        "ollama_timeout_seconds",
        "hardware_cache_ttl_seconds",
        "allow_sudo_dmidecode",
        "offline_strict",
    )

    @classmethod
    def get_effective_config(cls, session: Session) -> dict[str, Any]:
        defaults = get_settings()
        config: dict[str, Any] = {
            "ollama_base_url": defaults.ollama_base_url,
            "ollama_model": defaults.ollama_model,
            "ollama_timeout_seconds": defaults.ollama_timeout_seconds,
            "hardware_cache_ttl_seconds": defaults.hardware_cache_ttl_seconds,
            "allow_sudo_dmidecode": defaults.allow_sudo_dmidecode,
            "offline_strict": defaults.offline_strict,
            "app_version": defaults.app_version,
        }
        rows = session.query(AppSettingRecord).all()
        for row in rows:
            if row.key in cls.CONFIG_KEYS:
                try:
                    config[row.key] = json.loads(row.value_json)
                except ValueError:
                    pass
        return config

    @classmethod
    def get_settings_payload(cls, session: Session) -> SettingsPayload:
        cfg = cls.get_effective_config(session)
        ollama = OllamaClient(
            base_url=cfg["ollama_base_url"],
            model=cfg["ollama_model"],
            timeout_seconds=cfg["ollama_timeout_seconds"],
            offline_strict=cfg["offline_strict"],
        )
        status = ollama.check_status()
        return SettingsPayload(
            ollama_base_url=cfg["ollama_base_url"],
            ollama_model=cfg["ollama_model"],
            ollama_timeout_seconds=cfg["ollama_timeout_seconds"],
            hardware_cache_ttl_seconds=cfg["hardware_cache_ttl_seconds"],
            allow_sudo_dmidecode=cfg["allow_sudo_dmidecode"],
            offline_strict=cfg["offline_strict"],
            app_version=cfg["app_version"],
            available_models=status.available_models,
        )

    @classmethod
    def update_settings(
        cls,
        session: Session,
        update: SettingsUpdateRequest,
    ) -> SettingsPayload:
        current = cls.get_effective_config(session)
        proposed_strict = (
            update.offline_strict
            if update.offline_strict is not None
            else current["offline_strict"]
        )
        proposed_url = (
            update.ollama_base_url.rstrip("/")
            if update.ollama_base_url is not None
            else current["ollama_base_url"]
        )
        if proposed_strict and not is_local_url(proposed_url):
            raise ValueError(
                f"Offline-strict mode forbids non-local Ollama URL: {proposed_url}"
            )

        updates = update.model_dump(exclude_none=True)
        if "ollama_base_url" in updates:
            updates["ollama_base_url"] = updates["ollama_base_url"].rstrip("/")

        now = datetime.now(timezone.utc)
        for key, value in updates.items():
            if key not in cls.CONFIG_KEYS:
                continue
            existing = session.get(AppSettingRecord, key)
            serialized = json.dumps(value)
            if existing is None:
                session.add(
                    AppSettingRecord(
                        key=key,
                        value_json=serialized,
                        updated_at=now,
                    )
                )
            else:
                existing.value_json = serialized
                existing.updated_at = now
        session.flush()
        return cls.get_settings_payload(session)
