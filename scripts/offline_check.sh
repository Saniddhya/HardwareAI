#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "=== HardwareAI Offline Readiness Verification ==="

errors=0

# 1. Confirm no external cloud API keys or remote Ollama URL configured
if [[ -f "${ROOT_DIR}/.env" ]]; then
  ollama_url="$(grep -E '^HARDWAREAI_OLLAMA_BASE_URL=' "${ROOT_DIR}/.env" | cut -d= -f2- || true)"
  if [[ -n "${ollama_url}" && ! "${ollama_url}" =~ ^https?://(127\.0\.0\.1|localhost|\[::1\])(:[0-9]+)?/?$ ]]; then
    echo "[FAIL] Non-local Ollama URL configured: ${ollama_url}"
    errors=$((errors + 1))
  else
    echo "[OK] Local-only Ollama endpoint configured (${ollama_url:-http://127.0.0.1:11434})"
  fi

  if grep -Eq 'OPENAI_API_KEY|ANTHROPIC_API_KEY' "${ROOT_DIR}/.env"; then
    echo "[FAIL] External LLM API key variable found in .env"
    errors=$((errors + 1))
  else
    echo "[OK] No external cloud LLM API keys configured."
  fi
fi

# 2. Verify frontend does not reference external fonts or CDN URLs
if grep -RqsE "fonts\.googleapis\.com|fonts\.gstatic\.com|cdn\.jsdelivr\.net|unpkg\.com" "${ROOT_DIR}/frontend/app" "${ROOT_DIR}/frontend/components" 2>/dev/null; then
  echo "[FAIL] External CDN or Google Fonts reference found in frontend source."
  errors=$((errors + 1))
else
  echo "[OK] Frontend assets and fonts are 100% local."
fi

# 3. Verify local dependencies exist
if [[ ! -d "${ROOT_DIR}/frontend/node_modules" ]]; then
  echo "[FAIL] frontend/node_modules missing."
  errors=$((errors + 1))
else
  echo "[OK] Local frontend node_modules present."
fi

PYTHON_BIN="${ROOT_DIR}/backend/.venv/bin/python"
if [[ ! -x "${PYTHON_BIN}" ]]; then
  PYTHON_BIN="$(command -v python3 || true)"
fi

if [[ -z "${PYTHON_BIN}" ]]; then
  echo "[FAIL] Python runtime missing."
  errors=$((errors + 1))
else
  cd "${ROOT_DIR}/backend"
  "${PYTHON_BIN}" -c "import fastapi, uvicorn, pydantic, sqlalchemy, httpx; from app.database.session import init_db; init_db(); print('[OK] Python dependencies & local SQLite verified.')" || {
    echo "[FAIL] Python dependencies or SQLite check failed."
    errors=$((errors + 1))
  }
fi

# 4. Verify local Ollama API & model (loopback only, no internet required)
MODEL_NAME="${HARDWAREAI_OLLAMA_MODEL:-qwen2.5:7b-instruct}"
if curl -sf http://127.0.0.1:11434/api/tags >/tmp/hwai_ollama_tags.json 2>/dev/null; then
  echo "[OK] Local Ollama reachable at http://127.0.0.1:11434"
  if grep -q "${MODEL_NAME%%:*}" /tmp/hwai_ollama_tags.json; then
    echo "[OK] Local model '${MODEL_NAME}' found in Ollama."
  else
    echo "[WARN] Model '${MODEL_NAME}' not found locally in Ollama. Install before offline use."
  fi
  rm -f /tmp/hwai_ollama_tags.json
else
  echo "[WARN] Local Ollama daemon not running on 127.0.0.1:11434."
fi

if [[ "${errors}" -gt 0 ]]; then
  echo "Offline check failed with ${errors} error(s)."
  exit 1
fi

echo "Offline readiness verification passed."
