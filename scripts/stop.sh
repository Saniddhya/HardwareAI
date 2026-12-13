#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PID_DIR="${ROOT_DIR}/.pids"

stop_pid_file() {
  local name="$1"
  local pid_file="$2"
  if [[ ! -f "${pid_file}" ]]; then
    echo "[INFO] ${name} is not running (no PID file)."
    return 0
  fi

  local pid
  pid="$(cat "${pid_file}")"
  if [[ -n "${pid}" ]] && kill -0 "${pid}" 2>/dev/null; then
    echo "Stopping ${name} (PID ${pid})..."
    kill "${pid}" 2>/dev/null || true
    for _ in $(seq 1 15); do
      if ! kill -0 "${pid}" 2>/dev/null; then
        break
      fi
      sleep 0.3
    done
    if kill -0 "${pid}" 2>/dev/null; then
      kill -9 "${pid}" 2>/dev/null || true
    fi
    echo "[OK] Stopped ${name}."
  else
    echo "[INFO] Stale PID file removed for ${name}."
  fi
  rm -f "${pid_file}"
}

stop_pid_file "HardwareAI Frontend (Next.js)" "${PID_DIR}/frontend.pid"
stop_pid_file "HardwareAI Backend (FastAPI)" "${PID_DIR}/backend.pid"
