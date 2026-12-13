# AI Orchestration & Anti-Hallucination Design

HardwareAI uses a **backend-controlled deterministic orchestration loop** (`backend/app/agents/orchestrator.py`) instead of trusting raw LLM function calling.

## Execution Flow

1. **Pre-Flight Local Model Verification**
   - `OllamaClient.check_status()` queries `GET http://127.0.0.1:11434/api/tags` before any inference.
   - If Ollama is stopped or the configured model (e.g. `qwen2.5:7b-instruct`) is missing locally, `/api/v1/chat` immediately returns HTTP `503` (`LOCAL_LLM_UNAVAILABLE`). It never silently pulls models or fakes answers.

2. **Deterministic Intent Classification (`IntentDetector`)**
   - Maps user queries (and multi-turn follow-ups like `"Can I upgrade it?"` after a RAM question) to baseline approved tools (`ram_upgrade` -> `get_memory_topology`, `get_memory_summary`, `get_motherboard_info`).

3. **Bounded Tool Loop (`MAX_TOOL_ITERATIONS = 4`)**
   - Baseline tools run first through `ToolRegistry.execute()`.
   - The backend then prompts Ollama using `format: "json"` (requiring no native model tool-calling support) to check if additional registered tools are needed.
   - Every requested tool name and argument is validated by `ToolRegistry`. Invalid or injected requests are denied and audited.

4. **Fact Extraction & Limitation Tracking (`fact_extractor.py`)**
   - Extracts explicit `VerifiedFact` items (`category`, `label`, `value`, `source`, `status`) and `limitations` (`unavailable`, `permission_denied`, `unsupported`, and cache age).

5. **Grounded Synthesis & Safety Post-Check**
   - Ollama receives `HARDWAREAI_SYSTEM_PROMPT` plus the JSON `evidence_payload`.
   - If zero hardware domain facts were verified (e.g., all probes failed or unsupported), the backend guarantees the final answer includes:
     `"I cannot determine this hardware detail from the available system data."`
