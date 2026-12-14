#!/usr/bin/env bash
set -euo pipefail
if [[ "$(uname -s)" != Linux ]]; then echo "Run this setup script on Ubuntu 24.04 or another Linux build host." >&2; exit 1; fi
if command -v apt-get >/dev/null; then
  sudo apt-get update
  sudo apt-get install -y build-essential python3 python3-venv python3-dev nodejs npm libgtk-3-0 libnss3 libasound2
fi
command -v node >/dev/null || { echo "Install Node.js 18.18 or newer." >&2; exit 1; }
node -e 'const [major,minor]=process.versions.node.split(".").map(Number);if(major<18||(major===18&&minor<18))process.exit(1)' || { echo "Node.js 18.18+ required by Next.js 15." >&2; exit 1; }
(cd frontend && npm ci)
(cd desktop && npm install)
echo "Build dependencies installed. Run ./scripts/build-desktop.sh on Linux x86_64."
