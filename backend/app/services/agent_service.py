"""Local agent identity, pairing, and live status service."""

from __future__ import annotations

import hashlib
import platform
import secrets
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.agents.ollama_client import OllamaClient
from app.database.models import AgentPairingRecord
from app.schemas.api import AgentPairResponse, AgentStatusResponse
from app.services.hardware_service import HardwareService
from app.services.settings_service import SettingsService
from app.tools.executor import SecureExecutor


from app.utils.time import as_utc as _as_utc


class AgentService:
    """Manages local machine pairing and status diagnostics."""

    @staticmethod
    def _build_device_id(hostname: str) -> str:
        node_mac = uuid.getnode()
        raw = f"{hostname}:{platform.machine()}:{node_mac}"
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
        return f"hwai-{digest}"

    @classmethod
    def pair(cls, session: Session, client_name: str) -> AgentPairResponse:
        hostname = platform.node() or "localhost"
        device_id = cls._build_device_id(hostname)
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        now = datetime.now(timezone.utc)

        existing = (
            session.query(AgentPairingRecord)
            .filter(AgentPairingRecord.device_id == device_id)
            .first()
        )
        if existing is None:
            session.add(
                AgentPairingRecord(
                    device_id=device_id,
                    hostname=hostname,
                    client_name=client_name,
                    token_hash=token_hash,
                    paired_at=now,
                    last_seen_at=now,
                )
            )
        else:
            existing.client_name = client_name
            existing.token_hash = token_hash
            existing.last_seen_at = now
        session.flush()

        return AgentPairResponse(
            paired=True,
            device_id=device_id,
            hostname=hostname,
            pairing_token=raw_token,
            paired_at=now,
        )

    @classmethod
    def get_status(cls, session: Session) -> AgentStatusResponse:
        cfg = SettingsService.get_effective_config(session)
        executor = SecureExecutor(allow_sudo_dmidecode=cfg["allow_sudo_dmidecode"])
        hw_service = HardwareService(
            executor=executor,
            cache_ttl_seconds=cfg["hardware_cache_ttl_seconds"],
        )
        caps, _ = hw_service.get_category("capabilities", session=None, refresh=True)
        last_scan = hw_service.get_cached_last_scan_time(session)

        ollama = OllamaClient(
            base_url=cfg["ollama_base_url"],
            model=cfg["ollama_model"],
            timeout_seconds=cfg["ollama_timeout_seconds"],
            offline_strict=cfg["offline_strict"],
        )
        llm_status = ollama.check_status()

        hostname = platform.node() or "localhost"
        device_id = cls._build_device_id(hostname)
        pairing = (
            session.query(AgentPairingRecord)
            .filter(AgentPairingRecord.device_id == device_id)
            .first()
        )
        if pairing is not None:
            pairing.last_seen_at = datetime.now(timezone.utc)
            session.flush()

        return AgentStatusResponse(
            agent_connected=True,
            paired=pairing is not None,
            device_id=device_id,
            hostname=hostname,
            platform_system=caps.platform_system,  # type: ignore[attr-defined]
            os_supported=caps.os_supported,  # type: ignore[attr-defined]
            backend_healthy=True,
            llm_available=llm_status.reachable and llm_status.model_available,
            llm_error=llm_status.error,
            configured_model=llm_status.configured_model,
            available_models=llm_status.available_models,
            capabilities=caps,  # type: ignore[arg-type]
            last_scan_at=_as_utc(last_scan) if last_scan else None,
        )
