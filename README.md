# HardwareAI — Offline-First Linux Hardware Intelligence Assistant

HardwareAI inspects real Linux laptop hardware using read-only system utilities and answers natural-language questions via a local Ollama LLM without cloud APIs or internet connectivity.

## Project Structure

- `frontend/` — Next.js + TypeScript + Tailwind CSS + TanStack Query + Zustand web UI (8 screens)
- `backend/` — FastAPI + Pydantic + SQLAlchemy + SQLite + Secure Tool Engine + AI Orchestrator
- `scripts/` — `install.sh`, `start.sh`, `stop.sh`, `check_environment.sh`, `offline_check.sh`
- `docs/` — Architecture, security, hardware detection, AI orchestration, API reference, offline deployment, and interview preparation guides

## Quick Start (Linux)

```bash
cp .env.example .env
./scripts/install.sh
./scripts/offline_check.sh
./scripts/start.sh
```

- Frontend: `http://localhost:3000`
- Backend API: `http://127.0.0.1:8000/docs`
- Local Ollama: `http://127.0.0.1:11434`

## Running Tests

Backend (`pytest`):
```bash
python -m pytest backend/tests -v
```

Frontend (`vitest`):
```bash
cd frontend && npm test
```

## Linux desktop installers

The Ubuntu desktop build wraps the existing frontend and backend in Electron. Build `.deb` and AppImage packages on Ubuntu 24.04 x86_64:

```bash
./scripts/install-dependencies.sh
./scripts/build-desktop.sh
```

Install with `sudo apt install ./dist/HardwareAI-1.0.0-amd64.deb` and launch HardwareAI from the application menu, or run `dist/HardwareAI-1.0.0-x86_64.AppImage`. Ollama and a local model are separate requirements and are not bundled. See [installation](docs/INSTALLATION.md), [offline setup](docs/OFFLINE_SETUP.md), and [desktop deployment](docs/DESKTOP_DEPLOYMENT.md). Linux packages must be built and verified on Linux; Windows builds are not supported.

