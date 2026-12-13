"""Local Ollama HTTP client with strict offline validation and pre-flight model checks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import httpx

from app.core.config import get_settings, is_local_url


class OllamaError(Exception):
    """Base error for local Ollama interactions."""


class OllamaUnavailableError(OllamaError):
    """Raised when local Ollama daemon cannot be reached."""


class ModelNotFoundError(OllamaError):
    """Raised when the configured local model is not downloaded in Ollama."""


class OllamaResponseError(OllamaError):
    """Raised when Ollama returns an unexpected or invalid payload."""


@dataclass
class OllamaStatus:
    reachable: bool
    configured_model: str
    model_available: bool
    available_models: list[str]
    error: Optional[str] = None


class OllamaClient:
    """Synchronous/async wrapper around local Ollama REST API (`/api/tags`, `/api/chat`)."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        offline_strict: Optional[bool] = None,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.ollama_model
        self.timeout_seconds = timeout_seconds or settings.ollama_timeout_seconds
        self.offline_strict = (
            settings.offline_strict if offline_strict is None else offline_strict
        )

    def _validate_local_endpoint(self) -> None:
        if self.offline_strict and not is_local_url(self.base_url):
            raise OllamaUnavailableError(
                f"Offline-strict mode blocks non-local Ollama URL: {self.base_url}"
            )

    def list_local_models(self) -> list[str]:
        """Return list of model names currently stored in local Ollama."""
        self._validate_local_endpoint()
        try:
            with httpx.Client(timeout=min(5.0, self.timeout_seconds)) as client:
                resp = client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                payload = resp.json()
        except httpx.HTTPError as exc:
            raise OllamaUnavailableError(
                f"Local Ollama service unreachable at {self.base_url}: {exc}"
            ) from exc
        except ValueError as exc:
            raise OllamaResponseError(f"Invalid JSON from Ollama /api/tags: {exc}") from exc

        models = payload.get("models")
        if not isinstance(models, list):
            raise OllamaResponseError("Malformed Ollama /api/tags response: missing 'models' list.")

        names: list[str] = []
        for item in models:
            if isinstance(item, dict) and item.get("name"):
                names.append(str(item["name"]))
        return names

    def check_status(self, model_override: Optional[str] = None) -> OllamaStatus:
        """Verify Ollama reachability and whether the configured model is installed locally."""
        target = model_override or self.model
        try:
            models = self.list_local_models()
        except OllamaError as exc:
            return OllamaStatus(
                reachable=False,
                configured_model=target,
                model_available=False,
                available_models=[],
                error=str(exc),
            )

        available = target in models or any(m.split(":")[0] == target and ":" not in target for m in models)
        err = None
        if not available:
            err = (
                f"Configured model '{target}' is not installed locally in Ollama. "
                f"Available models: {', '.join(models) if models else 'none'}."
            )
        return OllamaStatus(
            reachable=True,
            configured_model=target,
            model_available=available,
            available_models=models,
            error=err,
        )

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        model_override: Optional[str] = None,
        temperature: float = 0.1,
        format_json: bool = False,
    ) -> str:
        """Send a chat completion request to local Ollama after verifying model availability."""
        target = model_override or self.model
        status = self.check_status(model_override=target)
        if not status.reachable:
            raise OllamaUnavailableError(status.error or "Ollama is unreachable.")
        if not status.model_available:
            raise ModelNotFoundError(status.error or f"Model '{target}' is not installed.")

        body: dict[str, Any] = {
            "model": target,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if format_json:
            body["format"] = "json"

        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.post(f"{self.base_url}/api/chat", json=body)
                resp.raise_for_status()
                payload = resp.json()
        except httpx.HTTPError as exc:
            raise OllamaUnavailableError(f"Ollama /api/chat failed: {exc}") from exc
        except ValueError as exc:
            raise OllamaResponseError(f"Invalid JSON from Ollama /api/chat: {exc}") from exc

        message_obj = payload.get("message")
        if not isinstance(message_obj, dict) or not isinstance(message_obj.get("content"), str):
            raise OllamaResponseError("Malformed Ollama /api/chat response: missing message.content.")

        content = message_obj["content"].strip()
        if not content:
            raise OllamaResponseError("Local LLM returned an empty response.")
        return content
