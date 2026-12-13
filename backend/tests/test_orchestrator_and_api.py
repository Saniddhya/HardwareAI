"""Tests for AI orchestration, anti-hallucination, Ollama failure handling, and FastAPI endpoints."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.agents.ollama_client import (
    ModelNotFoundError,
    OllamaClient,
    OllamaStatus,
    OllamaUnavailableError,
)
from app.agents.orchestrator import HardwareOrchestrator, UNAVAILABLE_FALLBACK_PHRASE
from app.main import create_app
from app.services.hardware_service import HardwareService
from app.tools.executor import CommandResult, FileReadResult, SecureExecutor
from app.tools.registry import ToolRegistry


def _make_mock_linux_executor() -> SecureExecutor:
    executor = SecureExecutor(platform_system="Linux")

    def fake_run(cid: str) -> CommandResult:
        if cid == "lscpu_json":
            return CommandResult(
                command_id=cid,
                status="ok",
                stdout=json.dumps(
                    {
                        "lscpu": [
                            {"field": "Architecture:", "data": "x86_64"},
                            {"field": "CPU(s):", "data": "8"},
                            {"field": "Thread(s) per core:", "data": "2"},
                            {"field": "Core(s) per socket:", "data": "4"},
                            {"field": "Socket(s):", "data": "1"},
                            {"field": "Vendor ID:", "data": "GenuineIntel"},
                            {"field": "Model name:", "data": "Intel(R) Core(TM) i7-1165G7 @ 2.80GHz"},
                        ]
                    }
                ),
            )
        if cid == "dmidecode_memory":
            return CommandResult(
                command_id=cid,
                status="ok",
                stdout="""
Handle 0x0010, DMI type 16, 23 bytes
Physical Memory Array
\tMaximum Capacity: 32 GB
\tNumber Of Devices: 2

Handle 0x0011, DMI type 17, 92 bytes
Memory Device
\tSize: 16 GB
\tForm Factor: SODIMM
\tLocator: DIMM 0
\tType: DDR4
\tSpeed: 3200 MT/s

Handle 0x0012, DMI type 17, 92 bytes
Memory Device
\tSize: No Module Installed
\tLocator: DIMM 1
""",
            )
        if cid == "lsblk_json":
            return CommandResult(
                command_id=cid,
                status="ok",
                stdout=json.dumps(
                    {
                        "blockdevices": [
                            {
                                "name": "nvme0n1",
                                "path": "/dev/nvme0n1",
                                "model": "WD Black SN770",
                                "size": 512110190592,
                                "type": "disk",
                                "rota": False,
                                "tran": "nvme",
                                "rm": False,
                                "children": [],
                            }
                        ]
                    }
                ),
            )
        if cid == "lspci_vmm":
            return CommandResult(
                command_id=cid,
                status="ok",
                stdout="Slot:\t00:02.0\nClass:\tVGA compatible controller [0300]\nVendor:\tIntel Corporation [8086]\nDevice:\tTigerLake-LP GT2 [Iris Xe Graphics] [9a49]\n",
            )
        if cid == "lspci_nnk":
            return CommandResult(
                command_id=cid,
                status="ok",
                stdout="00:02.0 VGA compatible controller [0300]: Intel Corporation [8086:9a49]\n\tKernel driver in use: i915\n",
            )
        return CommandResult(command_id=cid, status="missing", error="not installed")

    def fake_read(path: str) -> FileReadResult:
        if path == "/proc/meminfo":
            return FileReadResult(
                path=path,
                status="ok",
                content="MemTotal: 16384000 kB\nMemFree: 4096000 kB\nMemAvailable: 9000000 kB\n",
            )
        if path == "/etc/os-release":
            return FileReadResult(
                path=path,
                status="ok",
                content='PRETTY_NAME="Fedora Linux 41"\nVERSION_ID="41"\nID=fedora\n',
            )
        if path == "/proc/uptime":
            return FileReadResult(path=path, status="ok", content="3600.5 14400.0\n")
        if path == "/sys/class/dmi/id/board_vendor":
            return FileReadResult(path=path, status="ok", content="Dell Inc.")
        if path == "/sys/class/dmi/id/board_name":
            return FileReadResult(path=path, status="ok", content="0XPS13")
        return FileReadResult(path=path, status="missing", error="missing")

    executor.run_command = fake_run  # type: ignore[method-assign]
    executor.read_system_file = fake_read  # type: ignore[method-assign]
    return executor


def test_orchestrator_llm_unavailable_raises_clean_error(temp_db_env):
    hw_service = HardwareService(executor=_make_mock_linux_executor())
    registry = ToolRegistry(hw_service)
    ollama = MagicMock(spec=OllamaClient)
    ollama.check_status.return_value = OllamaStatus(
        reachable=False,
        configured_model="qwen2.5:7b-instruct",
        model_available=False,
        available_models=[],
        error="Connection refused",
    )
    orch = HardwareOrchestrator(tool_registry=registry, ollama_client=ollama)

    try:
        orch.run("What processor do I have?", history=[])
        assert False, "Expected OllamaUnavailableError"
    except OllamaUnavailableError as exc:
        assert "Connection refused" in str(exc)


def test_orchestrator_rejects_unauthorized_llm_tool_request_and_answers_grounded(temp_db_env):
    hw_service = HardwareService(executor=_make_mock_linux_executor())
    registry = ToolRegistry(hw_service)

    ollama = MagicMock(spec=OllamaClient)
    ollama.model = "qwen2.5:7b-instruct"
    ollama.check_status.return_value = OllamaStatus(
        reachable=True,
        configured_model="qwen2.5:7b-instruct",
        model_available=True,
        available_models=["qwen2.5:7b-instruct"],
    )
    # 1st chat call is tool planner requesting a forbidden tool; 2nd call is synthesis
    ollama.chat.side_effect = [
        json.dumps({"action": "call_tools", "tools": [{"name": "exec_bash", "arguments": {"cmd": "whoami"}}]}),
        "You have 16 GB DDR4 SODIMM installed in DIMM 0, 1 empty slot (DIMM 1), and motherboard max capacity is 32 GB, so you can upgrade RAM.",
    ]

    orch = HardwareOrchestrator(tool_registry=registry, ollama_client=ollama, max_iterations=2)
    result = orch.run("Can I upgrade my RAM?", history=[])

    tool_names = [t.tool_name for t in result.tool_executions]
    assert "get_memory_topology" in tool_names
    assert "exec_bash" in tool_names
    denied = [t for t in result.tool_executions if t.tool_name == "exec_bash"][0]
    assert denied.status == "denied"
    assert "32 GB" in result.answer


def test_orchestrator_forces_unavailable_phrase_when_no_domain_facts(temp_db_env):
    hw_service = HardwareService(executor=SecureExecutor(platform_system="Windows"))
    registry = ToolRegistry(hw_service)
    ollama = MagicMock(spec=OllamaClient)
    ollama.model = "qwen2.5:7b-instruct"
    ollama.check_status.return_value = OllamaStatus(
        reachable=True,
        configured_model="qwen2.5:7b-instruct",
        model_available=True,
        available_models=["qwen2.5:7b-instruct"],
    )
    ollama.chat.side_effect = [
        json.dumps({"action": "done", "tools": []}),
        "Here is a guess about your CPU.",  # Simulate hallucinated draft
    ]
    orch = HardwareOrchestrator(tool_registry=registry, ollama_client=ollama, max_iterations=2)
    res = orch.run("What processor does my laptop have?", history=[])
    assert UNAVAILABLE_FALLBACK_PHRASE in res.answer


def test_api_conversations_multi_turn_and_llm_503(temp_db_env):
    app = create_app()
    with TestClient(app) as client:
        # 1. Health check works even when Ollama is offline
        with patch("app.agents.ollama_client.OllamaClient.check_status") as mock_status:
            mock_status.return_value = OllamaStatus(
                reachable=False,
                configured_model="qwen2.5:7b-instruct",
                model_available=False,
                available_models=[],
                error="Offline test: Ollama not running",
            )
            r = client.get("/api/v1/health")
            assert r.status_code == 200
            assert r.json()["status"] == "degraded"
            assert r.json()["database_ok"] is True

            # Chat must return explicit 503 error when local LLM is unavailable
            r_chat = client.post("/api/v1/chat", json={"message": "How much RAM do I have?"})
            assert r_chat.status_code == 503
            assert r_chat.json()["detail"]["error_code"] == "LOCAL_LLM_UNAVAILABLE"

        # 2. Scan endpoint works and persists history
        r_scan = client.post("/api/v1/hardware/scan?sync=true", json={"force_refresh": True})
        assert r_scan.status_code == 202
        scan_data = r_scan.json()
        assert scan_data["progress_percent"] == 100

        # 3. Pair local agent
        r_pair = client.post("/api/v1/agent/pair", json={"client_name": "Pytest Client"})
        assert r_pair.status_code == 200
        assert r_pair.json()["paired"] is True

        # 4. Multi-turn conversation persistence with mocked local Ollama response
        with patch("app.agents.ollama_client.OllamaClient.check_status") as mock_status, patch(
            "app.agents.ollama_client.OllamaClient.chat"
        ) as mock_chat:
            mock_status.return_value = OllamaStatus(
                reachable=True,
                configured_model="qwen2.5:7b-instruct",
                model_available=True,
                available_models=["qwen2.5:7b-instruct"],
            )
            mock_chat.side_effect = [
                json.dumps({"action": "done", "tools": []}),
                "I cannot determine this hardware detail from the available system data.",
                json.dumps({"action": "done", "tools": []}),
                "I cannot determine this hardware detail from the available system data.",
            ]
            r1 = client.post("/api/v1/chat", json={"message": "What RAM do I have?"})
            assert r1.status_code == 200
            conv_id = r1.json()["conversation_id"]

            r2 = client.post(
                "/api/v1/chat",
                json={"message": "Can I upgrade it?", "conversation_id": conv_id},
            )
            assert r2.status_code == 200
            assert r2.json()["intent"] == "ram_upgrade_followup"

            r_list = client.get("/api/v1/conversations")
            assert len(r_list.json()) == 1
            assert r_list.json()[0]["message_count"] == 4

            r_detail = client.get(f"/api/v1/conversations/{conv_id}")
            assert r_detail.status_code == 200
            assert len(r_detail.json()["messages"]) == 4

            r_del = client.delete(f"/api/v1/conversations/{conv_id}")
            assert r_del.status_code == 200
            assert client.get(f"/api/v1/conversations/{conv_id}").status_code == 404
