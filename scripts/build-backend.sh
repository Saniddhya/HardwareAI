#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
command -v python3 >/dev/null || { echo "python3 is required" >&2; exit 1; }
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip
backend/.venv/bin/python -m pip install -r backend/requirements.txt pyinstaller
rm -rf backend/build backend/dist
backend/.venv/bin/pyinstaller --noconfirm --clean --onefile --name hardwareai-backend \
  --paths backend --collect-all uvicorn --collect-all fastapi --collect-all pydantic_settings \
  --collect-all sqlalchemy --collect-all httpx --collect-all dotenv \
  --hidden-import app.main --hidden-import uvicorn.logging --hidden-import uvicorn.loops.auto \
  --workpath backend/build --distpath backend/dist backend/desktop_entry.py
test -x backend/dist/hardwareai-backend || { echo "PyInstaller did not produce the backend executable" >&2; exit 1; }
echo "Backend ready: backend/dist/hardwareai-backend"
