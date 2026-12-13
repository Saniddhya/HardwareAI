#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PID_DIR="${ROOT_DIR}/.pids"
LOG_DIR="${ROOT_DIR}/logs"
BACKEND_PID_FILE="${PID_DIR}/backend.pid"
FRONTEND_PID_FILE="${PID_DIR}/frontend.pid"

mkdir -p "${PID_DIR}" "${LOG_DIR}" "${ROOT_DIR}/data"

is_running() {
  local pid_file="$1"
  if [[ -f "${pid_file}" ]]; then
    local pid
    pid="$(cat "${pid_file}")"
    if [[ -n "${pid}" ]] && kill -0 "${pid}" 2>/dev/null; then
      return 0
    fi
    rm -f "${pid_file}"
  fi
  return 1
}

if is_running "${BACKEND_PID_FILE}" || is_running "${FRONTEND_PID_FILE}"; then
  echo "[ERROR] HardwareAI appears to already be running. Run ./scripts/stop.sh first."
  exit 1
fi

PYTHON_BIN="${ROOT_DIR}/backend/.venv/bin/python"
if [[ ! -x "${PYTHON_BIN}" ]]; then
  PYTHON_BIN="$(command -v python3)"
fi

echo "Starting HardwareAI FastAPI backend on http://127.0.0.1:8000 ..."
cd "${ROOT_DIR}/backend"
nohup "${PYTHON_BIN}" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 \
  >"${LOG_DIR}/uvicorn.log" 2>&1 &
echo $! >"${BACKEND_PID_FILE}"

# Wait for backend health
for _ in $(seq 1 20); do
  if curl -sf http://127.0.0.1:8000/api/v1/health >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done

if ! kill -0 "$(cat "${BACKEND_PID_FILE}")" 2>/dev/null; then
  echo "[ERROR] FastAPI backend failed to start. Check ${LOG_DIR}/uvicorn.log"
  rm -f "${BACKEND_PID_FILE}"
  exit 1
fi

echo "Starting HardwareAI Next.js frontend on http://localhost:3000 ..."
cd "${ROOT_DIR}/frontend"
if [[ -d "${ROOT_DIR}/frontend/.next" ]]; then
  nohup npm run start >"${LOG_DIR}/nextjs.log" 2>&1 &
else
  nohup npm run dev >"${LOG_DIR}/nextjs.log" 2>&1 &
fi
echo $! >"${FRONTEND_PID_FILE}"

for _ in $(seq 1 30); do
  if curl -sf http://127.0.0.1:3000 >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done

if ! kill -0 "$(cat "${FRONTEND_PID_FILE}")" 2>/dev/null; then
  echo "[ERROR] Next.js frontend failed to start. Check ${LOG_DIR}/nextjs.log"
  "${ROOT_DIR}/scripts/stop.sh" || true
  exit 1
fi

echo "=== HardwareAI Running Locally ==="
echo "Frontend UI : http://localhost:3000"
echo "FastAPI API : http://127.0.0.1:8000/docs"
echo "Ollama URL  : http://127.0.0.1:11434"
echo "Stop with   : ./scripts/stop.sh"
