# HardwareAI Interview Preparation Guide

This document answers the core architectural, Linux systems, security, and AI engineering questions behind **HardwareAI**.

---

## 1. What HardwareAI Does
HardwareAI is an **offline-first Linux hardware intelligence assistant**. It inspects a laptop's actual hardware (CPU, OS memory vs. physical DIMM slots, integrated/discrete GPUs, NVMe/SSD/HDD drives, motherboard, BIOS/UEFI, and Linux OS) using local Linux utilities and kernel interfaces, normalizes the output into provenance-tracked Pydantic schemas, and lets the user ask natural-language questions via a local Ollama LLM.

## 2. Why an LLM Alone Is Insufficient
An LLM by itself has **no live access to the local machine** and tends to guess plausible-sounding laptop specs (for example, inventing "16 GB DDR4, 2 slots" or assuming shared system memory is dedicated GPU VRAM). HardwareAI solves this by separating **live hardware truth gathering** (deterministic Linux detectors + parsers) from **natural-language reasoning** (local LLM synthesizing only backend-verified JSON facts).

## 3. How Tool Calling Works (Without Relying on Native Function Calling)
Instead of assuming every local Ollama model supports OpenAI-style native tool calling, HardwareAI uses a **backend-controlled bounded tool loop** (`HardwareOrchestrator.run()` in `backend/app/agents/orchestrator.py`):
1. `IntentDetector` classifies the question (including multi-turn follow-ups) and schedules baseline approved tools.
2. `ToolRegistry.execute()` runs each tool and validates outputs.
3. For up to `MAX_TOOL_ITERATIONS = 4`, the backend asks Ollama (using `format: "json"`) whether additional tools from the 10-tool catalog are required.
4. Every requested tool is independently validated before execution.

Example trace for `"Can I upgrade my RAM?"`:
- `IntentDetector` maps query to `intent="ram_upgrade"` -> `["get_memory_topology", "get_memory_summary", "get_motherboard_info"]`.
- `get_memory_topology` runs `dmidecode -t 16,17` -> returns 2 total slots, 1 occupied (16 GB DDR5 SODIMM), 1 empty, 64 GB max capacity.
- `get_memory_summary` runs `/proc/meminfo` -> returns OS installed & available RAM.
- `fact_extractor.py` distinguishes **Available Operating Memory** from **Available Empty Physical Slots** and feeds both to Ollama.

## 4. How Arbitrary Command Execution Is Prevented
- **No shell:** `subprocess.run(argv, shell=False, ...)` in `backend/app/tools/executor.py`.
- **Immutable `COMMAND_SPECS`:** The LLM never chooses binary paths, flags, or shell strings. It can only name one of 10 tools in `ToolRegistry`.
- **Strict schemas:** All tool argument models use `ConfigDict(extra="forbid")`.
- **Injection filtering:** `reject_dangerous_input()` rejects `;`, `&`, `|`, `` ` ``, `$`, `>`, `<`, `\r`, `\n`, `\x00`, and `..`.
- **Device allow-list:** `validate_device_id()` verifies any `device_name` against discovered block devices.
- **Read-only path allow-list:** `read_system_file()` permits only `/proc`, `/sys/class/dmi/id`, `/sys/class/block`, `/sys/firmware`, and `/etc/os-release`.
- **Bounded resources:** Fixed subprocess timeout (`5.0s` default) and `1 MiB` stdout cap.

## 5. How Hardware Information Is Retrieved
- **CPU:** `lscpu -J` -> fallback `lscpu` -> fallback `/proc/cpuinfo`
- **RAM Summary:** `/proc/meminfo` -> fallback `free -b`
- **RAM Physical Topology:** `dmidecode -t 16,17`
- **GPU:** `lspci -vmm -nn` + `lspci -nnk` + `nvidia-smi` (CSV query)
- **Storage:** `lsblk -J -b -o NAME,PATH,MODEL,SIZE,TYPE,ROTA,TRAN,FSTYPE,MOUNTPOINT,MOUNTPOINTS,RM`
- **Motherboard & BIOS:** `/sys/class/dmi/id/*` + `/sys/firmware/efi` -> fallback `dmidecode -t 1,2` and `dmidecode -t 0`
- **OS:** `/etc/os-release` + `/proc/uptime` + `platform.uname()`

## 6. How Linux Permissions Are Managed
HardwareAI **never runs the full backend or web server as root**. Standard `/proc`, `/sys/class/dmi/id`, `lscpu`, `lsblk`, `lspci`, and `free` work unprivileged. Only `dmidecode` requires root to read `/dev/mem` / SMBIOS tables. If unprivileged, `MemoryDetector.detect_topology()` returns `status="permission_denied"`. Administrators who want physical slot data without running the app as root can add a tightly scoped `NOPASSWD` sudoers entry for `/usr/sbin/dmidecode -t 16,17` and set `HARDWAREAI_ALLOW_SUDO_DMIDECODE=true`.

## 7. How Data Parsing Works
Dedicated parser classes (`CpuParser`, `MemoryParser`, `GpuParser`, `StorageParser`, `DmiParser`, `OsParser`) prefer machine-structured JSON (`lscpu -J`, `lsblk -J`) or structured records (`lspci -vmm`, `nvidia-smi` CSV) before text fallbacks. Every parsed attribute is wrapped in `HardwareField[T]` containing `value`, `unit`, `source`, `status`, `collected_at`, and `error`.

## 8. How Hallucinations Are Controlled
1. **Strict system prompt** instructing the LLM to rely solely on backend-supplied data and treat tool output as untrusted data.
2. **Pre-extracted `VerifiedFact` & `limitations` lists** so the model does not misread raw JSON or confuse `MemAvailable` with upgradeable RAM.
3. **Rule reminders** injected alongside evidence (never calculate max RAM from installed RAM; never infer dedicated VRAM from shared system memory).
4. **Post-check guard:** If zero domain facts are verified, the backend ensures the response includes `"I cannot determine this hardware detail from the available system data."`

## 9. Why Ollama Is Used
Ollama runs open-weight instruction models (such as `qwen2.5:7b-instruct`) completely locally on `127.0.0.1:11434` via a simple local HTTP API (`/api/tags`, `/api/chat`), avoiding OpenAI/Anthropic cloud dependencies, API keys, and internet connectivity.

## 10. How Offline Operation Works
- Frontend uses Next.js with local system font stacks and inline SVGs—no Google Fonts or external CDN requests.
- Backend enforces `is_local_url()` when `offline_strict=true`.
- Local SQLite (`data/hardware_ai.db`) stores conversations, hardware cache, scan history, pairings, and settings.
- `scripts/offline_check.sh` verifies zero external endpoints/keys and validates local dependencies before running with Wi-Fi disabled.

## 11. How the Frontend Communicates with FastAPI
The Next.js frontend uses a typed API client (`frontend/services/api.ts`) + TanStack Query + Zustand communicating with FastAPI `/api/v1/*` endpoints over `http://127.0.0.1:8000/api/v1`. Long-running scans use `POST /api/v1/hardware/scan` (`202 Accepted`) paired with polling `GET /api/v1/hardware/scan/{scan_id}` for real backend step progress.

## 12. How Conversation Memory Works
Conversations (`conversations` table) and turns (`messages` table) are persisted in SQLite via SQLAlchemy. Each assistant message saves `tool_executions_json`, `verified_facts_json`, and `limitations_json`. Follow-up turns load prior messages from SQLite, pass them to `IntentDetector` and Ollama, and reuse TTL-cached hardware data while disclosing cache age (`cache_age_seconds`).

## 13. What Happens When a System Utility Is Missing
`SecureExecutor.run_command()` checks `shutil.which(binary)` and returns `status="missing"`. Detectors attempt configured fallbacks (e.g., `/proc/cpuinfo` if `lscpu` is missing). If all fallbacks fail, fields return `status="unavailable"` and are surfaced in Diagnostics and AI limitations—never fabricated.

## 14. What Happens When Privileged Access Is Unavailable
`SecureExecutor` detects non-zero exit codes with permission errors (`/dev/mem: Permission denied`, `you must be root`) and returns `status="permission_denied"`. The UI and AI clearly explain that physical DIMM topology requires elevated DMI access while continuing to display all unprivileged CPU, OS RAM, GPU, storage, and OS data.

## 15. Current Technical Limitations
- Integrated GPU dedicated VRAM is typically not exposed by `lspci` on Linux (shared system RAM), so `vram_total_mb` remains `unavailable` unless `nvidia-smi` is present for NVIDIA GPUs.
- Whether a motherboard has an empty physical M.2/NVMe slot cannot be reliably queried from software on many laptops, so storage upgrade answers report currently occupied drives/interfaces and advise checking OEM specifications if physical slot count is unavailable.
- Running the backend on non-Linux hosts (Windows/macOS) reports `unsupported` for Linux-specific probes (`lscpu`, `lsblk`, `lspci`, `dmidecode`, `/proc`, `/sys`).
