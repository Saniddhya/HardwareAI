"""Structured logging and security audit helpers."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Optional

from app.core.config import get_settings


def setup_logging(logs_dir: Optional[Path] = None) -> logging.Logger:
    """Configure application and audit loggers."""
    settings = get_settings()
    target_dir = logs_dir or settings.logs_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger("hardwareai")
    if root_logger.handlers:
        return root_logger

    root_logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    root_logger.addHandler(stream_handler)

    app_file = RotatingFileHandler(
        target_dir / "backend.log",
        maxBytes=2_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    app_file.setFormatter(formatter)
    root_logger.addHandler(app_file)

    audit_logger = logging.getLogger("hardwareai.audit")
    audit_logger.setLevel(logging.INFO)
    audit_file = RotatingFileHandler(
        target_dir / "security_audit.log",
        maxBytes=2_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    audit_file.setFormatter(logging.Formatter("%(message)s"))
    audit_logger.addHandler(audit_file)
    audit_logger.propagate = False

    return root_logger


def log_security_event(
    event_type: str,
    detail: dict[str, Any],
    allowed: bool = True,
) -> None:
    """Record a structured security audit entry."""
    audit_logger = logging.getLogger("hardwareai.audit")
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "allowed": allowed,
        **detail,
    }
    audit_logger.info(json.dumps(payload, default=str))
