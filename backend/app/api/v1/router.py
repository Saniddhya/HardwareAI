"""Versioned FastAPI endpoints (`/api/v1`)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.agents.ollama_client import (
    ModelNotFoundError,
    OllamaClient,
    OllamaError,
    OllamaUnavailableError,
)
from app.agents.orchestrator import HardwareOrchestrator
from app.core.config import get_settings, is_local_url
from app.database.session import check_database_health, get_db, get_session_factory
from app.schemas.api import (
    AgentPairRequest,
    AgentPairResponse,
    AgentStatusResponse,
    CacheClearResponse,
    ChatRequest,
    ChatResponse,
    ConversationDetail,
    ConversationSummary,
    HardwareDetailsResponse,
    HardwareSummaryResponse,
    HealthResponse,
    ScanHistoryItem,
    ScanStartRequest,
    ScanStatusResponse,
    SettingsPayload,
    SettingsUpdateRequest,
)
from app.schemas.hardware import HardwareCapabilities, OsInfo
from app.services.agent_service import AgentService
from app.services.conversation_service import ConversationService
from app.services.hardware_service import HardwareService
from app.services.settings_service import SettingsService
from app.tools.executor import SecureExecutor
from app.tools.registry import ToolRegistry, ToolSpec

router = APIRouter(prefix="/api/v1", tags=["HardwareAI v1"])


@router.post("/ollama/pull")
def pull_configured_ollama_model() -> dict[str, str]:
    """Explicitly request the configured model from the local Ollama service."""
    settings = get_settings()
    if not is_local_url(settings.ollama_base_url):
        raise HTTPException(status_code=400, detail="Model downloads are restricted to local Ollama.")
    try:
        with httpx.Client(timeout=httpx.Timeout(1800.0, connect=5.0)) as client:
            response = client.post(
                f"{settings.ollama_base_url}/api/pull",
                json={"name": settings.ollama_model, "stream": False},
            )
            response.raise_for_status()
            payload = response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Could not download the model from local Ollama: {exc}",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Local Ollama returned an invalid model download response.",
        ) from exc
    if payload.get("status") != "success":
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(payload.get("error") or "Local Ollama did not confirm model installation."),
        )
    return {"status": "success", "model": settings.ollama_model}


def _build_hardware_service(session: Session) -> HardwareService:
    cfg = SettingsService.get_effective_config(session)
    executor = SecureExecutor(allow_sudo_dmidecode=cfg["allow_sudo_dmidecode"])
    return HardwareService(
        executor=executor,
        cache_ttl_seconds=cfg["hardware_cache_ttl_seconds"],
    )


def _run_scan_background(scan_id: str, force_refresh: bool) -> None:
    factory = get_session_factory()
    session = factory()
    try:
        hw_service = _build_hardware_service(session)
        hw_service.execute_scan_job(session, scan_id, force_refresh=force_refresh)
    finally:
        session.close()


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    settings = get_settings()
    cfg = SettingsService.get_effective_config(db)
    db_ok = check_database_health(db)
    ollama = OllamaClient(
        base_url=cfg["ollama_base_url"],
        model=cfg["ollama_model"],
        timeout_seconds=cfg["ollama_timeout_seconds"],
        offline_strict=cfg["offline_strict"],
    )
    llm_status = ollama.check_status()
    overall = "ok" if (db_ok and llm_status.reachable and llm_status.model_available) else "degraded"
    return HealthResponse(
        status=overall,
        app_name=settings.app_name,
        version=settings.app_version,
        offline_strict=bool(cfg["offline_strict"]),
        database_ok=db_ok,
        ollama_reachable=llm_status.reachable,
        configured_model=llm_status.configured_model,
        configured_model_available=llm_status.model_available,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/agent/status", response_model=AgentStatusResponse)
def get_agent_status(db: Session = Depends(get_db)) -> AgentStatusResponse:
    return AgentService.get_status(db)


@router.post("/agent/pair", response_model=AgentPairResponse)
def pair_agent(
    payload: AgentPairRequest,
    db: Session = Depends(get_db),
) -> AgentPairResponse:
    return AgentService.pair(db, payload.client_name)


@router.get("/system/info", response_model=OsInfo)
def get_system_info(
    refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> OsInfo:
    hw_service = _build_hardware_service(db)
    os_info, _ = hw_service.get_category("os", session=db, refresh=refresh)
    return os_info  # type: ignore[return-value]


@router.post(
    "/hardware/scan",
    response_model=ScanStatusResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def start_hardware_scan(
    background_tasks: BackgroundTasks,
    payload: Optional[ScanStartRequest] = None,
    sync: bool = Query(default=False, description="Run scan synchronously when true"),
    db: Session = Depends(get_db),
) -> ScanStatusResponse:
    req = payload or ScanStartRequest()
    hw_service = _build_hardware_service(db)
    try:
        scan = hw_service.create_scan_job(db, categories=req.categories)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if sync:
        return hw_service.execute_scan_job(
            db, scan.scan_id, force_refresh=req.force_refresh
        )

    background_tasks.add_task(_run_scan_background, scan.scan_id, req.force_refresh)
    return hw_service.get_scan_status(db, scan.scan_id)


@router.get("/hardware/scan/{scan_id}", response_model=ScanStatusResponse)
def get_hardware_scan_status(
    scan_id: str,
    db: Session = Depends(get_db),
) -> ScanStatusResponse:
    hw_service = _build_hardware_service(db)
    try:
        return hw_service.get_scan_status(db, scan_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/hardware/scans", response_model=list[ScanHistoryItem])
def list_hardware_scans(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[ScanHistoryItem]:
    hw_service = _build_hardware_service(db)
    return hw_service.list_scan_history(db, limit=limit)


@router.get("/hardware/summary", response_model=HardwareSummaryResponse)
def get_hardware_summary(
    refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> HardwareSummaryResponse:
    hw_service = _build_hardware_service(db)
    overview = hw_service.get_system_overview(session=db, refresh=refresh)
    last_scan = hw_service.get_cached_last_scan_time(db)
    return HardwareSummaryResponse(overview=overview, last_scan_at=last_scan)


@router.get("/hardware/details", response_model=HardwareDetailsResponse)
def get_hardware_details(
    refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> HardwareDetailsResponse:
    hw_service = _build_hardware_service(db)
    overview = hw_service.get_system_overview(session=db, refresh=refresh)
    return HardwareDetailsResponse(
        os=overview.os,
        cpu=overview.cpu,
        memory_summary=overview.memory_summary,
        memory_topology=overview.memory_topology,
        gpu=overview.gpu,
        storage=overview.storage,
        motherboard=overview.motherboard,
        bios=overview.bios,
        capabilities=overview.capabilities,
        collected_at=overview.collected_at,
        is_stale=overview.is_stale,
        cache_age_seconds=overview.cache_age_seconds,
    )


@router.get("/hardware/capabilities", response_model=HardwareCapabilities)
def get_hardware_capabilities(
    refresh: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> HardwareCapabilities:
    hw_service = _build_hardware_service(db)
    caps, _ = hw_service.get_category("capabilities", session=db, refresh=refresh)
    return caps  # type: ignore[return-value]


@router.get("/tools", response_model=list[ToolSpec])
def list_allowed_tools(db: Session = Depends(get_db)) -> list[ToolSpec]:
    hw_service = _build_hardware_service(db)
    registry = ToolRegistry(hw_service)
    return registry.list_specs()


@router.post("/cache/clear", response_model=CacheClearResponse)
def clear_hardware_cache(db: Session = Depends(get_db)) -> CacheClearResponse:
    hw_service = _build_hardware_service(db)
    cleared = hw_service.clear_cache(db)
    return CacheClearResponse(
        cleared_entries=cleared,
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/chat", response_model=ChatResponse)
def chat_with_hardware_ai(
    payload: ChatRequest,
    db: Session = Depends(get_db),
) -> ChatResponse:
    cfg = SettingsService.get_effective_config(db)
    hw_service = _build_hardware_service(db)
    registry = ToolRegistry(hw_service)
    ollama = OllamaClient(
        base_url=cfg["ollama_base_url"],
        model=cfg["ollama_model"],
        timeout_seconds=cfg["ollama_timeout_seconds"],
        offline_strict=cfg["offline_strict"],
    )
    orchestrator = HardwareOrchestrator(tool_registry=registry, ollama_client=ollama)

    try:
        conv = ConversationService.get_or_create_conversation(
            db,
            payload.conversation_id,
            payload.message,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    history = ConversationService.get_history_for_llm(db, conv.id)

    try:
        result = orchestrator.run(
            payload.message,
            history=history,
            session=db,
            force_refresh=payload.force_refresh,
        )
    except (OllamaUnavailableError, ModelNotFoundError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error_code": "LOCAL_LLM_UNAVAILABLE",
                "message": str(exc),
                "configured_model": cfg["ollama_model"],
                "ollama_base_url": cfg["ollama_base_url"],
            },
        ) from exc
    except OllamaError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "error_code": "LOCAL_LLM_INVALID_RESPONSE",
                "message": str(exc),
            },
        ) from exc

    ConversationService.add_message(db, conv, role="user", content=payload.message)
    assistant_msg = ConversationService.add_message(
        db,
        conv,
        role="assistant",
        content=result.answer,
        tool_executions=result.tool_executions,
        verified_facts=result.verified_facts,
        limitations=result.limitations,
    )

    return ChatResponse(
        conversation_id=conv.id,
        message_id=assistant_msg.id,
        answer=result.answer,
        intent=result.intent,
        tool_executions=result.tool_executions,
        verified_facts=result.verified_facts,
        limitations=result.limitations,
        llm_model=result.llm_model,
        llm_available=result.llm_available,
        cache_age_seconds=result.cache_age_seconds,
        created_at=datetime.now(timezone.utc),
    )


@router.get("/conversations", response_model=list[ConversationSummary])
def list_conversations(db: Session = Depends(get_db)) -> list[ConversationSummary]:
    return ConversationService.list_conversations(db)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
) -> ConversationDetail:
    detail = ConversationService.get_conversation_detail(db, conversation_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return detail


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_200_OK)
def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    deleted = ConversationService.delete_conversation(db, conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"deleted": True}


@router.get("/settings", response_model=SettingsPayload)
def get_app_settings(db: Session = Depends(get_db)) -> SettingsPayload:
    return SettingsService.get_settings_payload(db)


@router.put("/settings", response_model=SettingsPayload)
def update_app_settings(
    payload: SettingsUpdateRequest,
    db: Session = Depends(get_db),
) -> SettingsPayload:
    try:
        return SettingsService.update_settings(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
