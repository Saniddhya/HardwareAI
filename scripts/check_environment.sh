#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "=== HardwareAI Environment Check ==="
echo "Project root: ${ROOT_DIR}"

if [[ "$(uname -s)" != "Linux" ]]; then
  echo "[WARN] Host OS is $(uname -s). Full hardware inspection requires Linux."
else
  echo "[OK] Linux OS detected: $(grep -E '^PRETTY_NAME=' /etc/os-release 2>/dev/null | cut -d= -f2- | tr -d '"' || uname -a)"
fi

check_cmd() {
  local name="$1"
  local required="$2"
  if command -v "$name" >/dev/null 2>&1; then
    echo "[OK] $name -> $(command -v "$name")"
    return 0
  else
    if [[ "$required" == "required" ]]; then
      echo "[MISSING][REQUIRED] $name not found on PATH."
      return 1
    else
      echo "[MISSING][OPTIONAL] $name not found on PATH."
      return 0
    fi
  fi
}

failures=0
check_cmd python3 required || failures=$((failures + 1))
check_cmd node required || failures=$((failures + 1))
check_cmd npm required || failures=$((failures + 1))
check_cmd ollama required || failures=$((failures + 1))

echo "--- Linux Hardware Utilities ---"
check_cmd lscpu optional
check_cmd free optional
check_cmd lsblk optional
check_cmd lspci optional
check_cmd dmidecode optional
check_cmd nvidia-smi optional

echo "--- Python Version ---"
if command -v python3 >/dev/null 2>&1; then
  python3 -c 'import sys; print(f"Python {sys.version.split()[0]}"); assert sys.version_info >= (3, 10)' || {
    echo "[ERROR] Python 3.10+ (3.11+ recommended) is required."
    failures=$((failures + 1))
  }
fi

if [[ "$failures" -gt 0 ]]; then
  echo "Environment check failed with ${failures} missing required prerequisite(s)."
  exit 1
fi

echo "Environment check passed."
