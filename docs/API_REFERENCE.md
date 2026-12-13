# API Reference (`/api/v1`)

Base URL: `http://127.0.0.1:8000/api/v1` (Interactive OpenAPI docs at `http://127.0.0.1:8000/docs`).

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/health` | Backend, SQLite, and local Ollama availability check |
| `GET` | `/api/v1/agent/status` | Device ID, pairing state, LLM readiness, utilities, and permissions |
| `POST` | `/api/v1/agent/pair` | Pair local web console and issue a local session pairing token |
| `GET` | `/api/v1/system/info` | Operating system & kernel details (`OsInfo`) |
| `POST` | `/api/v1/hardware/scan` | Start hardware scan (`202 Accepted`; supports `?sync=true`) |
| `GET` | `/api/v1/hardware/scan/{scan_id}` | Poll real per-category progress and final `SystemOverview` |
| `GET` | `/api/v1/hardware/scans` | Recent hardware scan history |
| `GET` | `/api/v1/hardware/summary` | Cached or fresh `SystemOverview` + `last_scan_at` |
| `GET` | `/api/v1/hardware/details` | Detailed hardware inventory across all subsystems |
| `GET` | `/api/v1/hardware/capabilities` | Available/missing utilities and permission diagnostics |
| `GET` | `/api/v1/tools` | List the 10 fixed allow-listed hardware tools |
| `POST` | `/api/v1/cache/clear` | Clear SQLite hardware cache |
| `POST` | `/api/v1/chat` | Send conversational query; returns `503` if local LLM unavailable |
| `GET` | `/api/v1/conversations` | List saved SQLite conversations |
| `GET` | `/api/v1/conversations/{conversation_id}` | Load full conversation messages, facts, and tool executions |
| `DELETE` | `/api/v1/conversations/{conversation_id}` | Delete conversation and cascade messages |
| `GET` | `/api/v1/settings` | Read local configuration and installed Ollama models |
| `PUT` | `/api/v1/settings` | Update settings (enforces local-only Ollama URL in strict mode) |
