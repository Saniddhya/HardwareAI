# HardwareAI System Architecture

HardwareAI is a local-first Linux hardware intelligence assistant built with a strict separation between user interface, API orchestration, tool validation, system inspection, data parsing, and local LLM synthesis.

## High-Level Data Flow

```text
USER
  |
  v
Next.js Frontend (127.0.0.1:3000)
  |  REST JSON via TanStack Query + Zustand
  v
FastAPI Backend (127.0.0.1:8000)
  |
  +---> SQLite Persistence (conversations, messages, hardware_cache, hardware_scans, agent_pairings, app_settings)
  |
  v
AI Orchestration Engine (backend/app/agents/)
  |  1. Pre-flight check: verify local Ollama & configured model
  |  2. Intent detection (IntentDetector)
  |  3. Bounded LLM tool loop (max_tool_iterations = 4)
  |  4. Fixed Tool Registry validation (ToolRegistry)
  v
Secure Execution Engine (backend/app/tools/executor.py)
  |  shell=False, allow-listed COMMAND_SPECS, timeouts, output size caps, safe /proc & /sys reader
  v
Linux Hardware Detectors & Parsers (backend/app/hardware/ + backend/app/parsers/)
  |  lscpu -J, free -b, lsblk -J, lspci -vmm -nn, nvidia-smi, dmidecode, /proc, /sys/class/dmi/id
  v
Normalized Pydantic Hardware JSON (value, unit, source, status, collected_at, error)
  |
  v
Fact & Limitation Extractor -> Grounded Local Ollama Synthesis -> Frontend Response
```

## Module Responsibilities

| Layer | Directory | Responsibility |
| --- | --- | --- |
| Configuration & Audit | `backend/app/core/` | Environment settings, offline-strict loopback URL enforcement, rotating app & security audit logs |
| Schemas | `backend/app/schemas/` | Provenance-tracked `HardwareField[T]` models and strict `extra="forbid"` API contracts |
| Secure Execution | `backend/app/tools/executor.py` | Non-shell subprocess runner (`shell=False`), fixed command map, `/proc` & `/sys` path allow-listing |
| Tool Registry | `backend/app/tools/registry.py` | Exactly 10 read-only tools with Pydantic argument validation and device ID verification |
| Parsers | `backend/app/parsers/` | Structured JSON and text parsers for CPU, RAM, GPU, storage, DMI, and OS |
| Hardware Detectors | `backend/app/hardware/` | Fallback chains per subsystem (e.g., `lscpu -J` -> `lscpu` -> `/proc/cpuinfo`) |
| AI Orchestration | `backend/app/agents/` | Ollama pre-flight verification, intent classification, bounded tool loop, anti-hallucination post-checks |
| Services & Persistence | `backend/app/services/`, `backend/app/database/` | SQLite WAL-mode ORM, TTL hardware cache, scan job state, conversation history, pairing |
| Web Frontend | `frontend/` | 8 Next.js App Router pages styled with local Tailwind CSS and Lucide icons |
