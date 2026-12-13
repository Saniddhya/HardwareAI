#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
FRONTEND_DIR="${ROOT_DIR}/frontend"
VENV_DIR="${BACKEND_DIR}/.venv"

echo "=== HardwareAI Local Installation ==="

if [[ "$(uname -s)" != "Linux" ]]; then
  echo "[ERROR] install.sh is designed for Linux distributions."
  echo "Detected OS: $(uname -s)"
  exit 1
fi

if [[ -f /etc/os-release ]]; then
  echo "Distribution: $(grep -E '^PRETTY_NAME=' /etc/os-release | cut -d= -f2- | tr -d '"')"
else
  echo "[WARN] /etc/os-release not found."
fi

"${ROOT_DIR}/scripts/check_environment.sh"

# Check Node.js >= 18
NODE_MAJOR="$(node -v | sed 's/^v//' | cut -d. -f1)"
if [[ "${NODE_MAJOR}" -lt 18 ]]; then
  echo "[ERROR] Node.js 18+ is required (found $(node -v))."
  exit 1
fi

mkdir -p "${ROOT_DIR}/data" "${ROOT_DIR}/logs" "${ROOT_DIR}/models" "${ROOT_DIR}/.pids"

if [[ ! -f "${ROOT_DIR}/.env" && -f "${ROOT_DIR}/.env.example" ]]; then
  cp "${ROOT_DIR}/.env.example" "${ROOT_DIR}/.env"
  echo "[OK] Created .env from .env.example"
fi

# Create Python virtual environment
if [[ ! -d "${VENV_DIR}" ]]; then
  python3 -m venv "${VENV_DIR}"
  echo "[OK] Created Python virtualenv at ${VENV_DIR}"
fi

# Install backend dependencies (do not silently pull from internet if offline)
echo "Installing backend dependencies..."
"${VENV_DIR}/bin/pip" install -r "${BACKEND_DIR}/requirements.txt" || {
  echo "[ERROR] Failed to install Python dependencies. If offline, pre-populate a local wheelhouse and run:"
  echo "  ${VENV_DIR}/bin/pip install --no-index --find-links=/path/to/wheels -r ${BACKEND_DIR}/requirements.txt"
  exit 1
}

# Install frontend dependencies & build production bundle
echo "Installing frontend dependencies..."
cd "${FRONTEND_DIR}"
if [[ -d "${FRONTEND_DIR}/node_modules" ]]; then
  echo "[OK] node_modules already present; running npm ci --offline || npm install"
  npm ci --offline 2>/dev/null || npm install
else
  npm install || {
    echo "[ERROR] Failed to install Node dependencies. If offline, copy node_modules or local npm cache first."
    exit 1
  }
fi
npm run build

# Verify local Ollama model availability (never auto-pull silently)
MODEL_NAME="${HARDWAREAI_OLLAMA_MODEL:-qwen2.5:7b-instruct}"
echo "Checking local Ollama model '${MODEL_NAME}'..."
if ! curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  echo "[WARN] Ollama daemon is not responding at http://127.0.0.1:11434."
  echo "Start Ollama with: ollama serve"
elif ! curl -sf http://127.0.0.1:11434/api/tags | grep -q "${MODEL_NAME%%:*}"; then
  echo "[WARN] Local model '${MODEL_NAME}' was not detected in Ollama."
  echo "When online, download it explicitly with: ollama pull ${MODEL_NAME}"
else
  echo "[OK] Local Ollama model detected."
fi

# Prepare local SQLite database
echo "Initializing local SQLite database..."
cd "${BACKEND_DIR}"
"${VENV_DIR}/bin/python" -c "from app.database.session import init_db; init_db(); print('[OK] SQLite database initialized.')"

echo "=== Installation Complete ==="
echo "Run ./scripts/offline_check.sh to verify offline readiness, then ./scripts/start.sh"
