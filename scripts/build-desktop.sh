#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
if [[ "$(uname -s)" != Linux ]]; then echo "Linux packaging must run on Linux (target: Ubuntu 24.04 x86_64)." >&2; exit 1; fi
command -v node >/dev/null || { echo "Node.js is required" >&2; exit 1; }
command -v npm >/dev/null || { echo "npm is required" >&2; exit 1; }
if [[ ! -d frontend/node_modules ]]; then (cd frontend && npm ci); fi
(cd frontend && npm run build)
"$ROOT_DIR/scripts/build-backend.sh"
if [[ ! -d desktop/node_modules ]]; then (cd desktop && npm install); fi
rm -rf dist
(cd desktop && npm run dist:linux -- --x64)
shopt -s nullglob
debs=(dist/*.deb)
apps=(dist/*.AppImage)
[[ ${#debs[@]} -eq 1 ]] || { echo "Expected one Debian artifact; found ${#debs[@]}" >&2; exit 1; }
[[ ${#apps[@]} -eq 1 ]] || { echo "Expected one AppImage artifact; found ${#apps[@]}" >&2; exit 1; }
mv "${debs[0]}" dist/HardwareAI-1.0.0-amd64.deb
mv "${apps[0]}" dist/HardwareAI-1.0.0-x86_64.AppImage
chmod +x dist/HardwareAI-1.0.0-x86_64.AppImage
(cd dist && sha256sum HardwareAI-1.0.0-amd64.deb HardwareAI-1.0.0-x86_64.AppImage > SHA256SUMS)
echo "Artifacts verified in dist/ (checksums: dist/SHA256SUMS)"
