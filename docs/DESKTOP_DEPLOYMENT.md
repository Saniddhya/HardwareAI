# HardwareAI desktop deployment

HardwareAI uses the existing Next.js application as a locally served production build, Electron for the desktop window, and the existing FastAPI service as a bundled PyInstaller executable. Static export is not used because the application uses Next.js runtime routes. The installer does not bundle Ollama or an AI model.

## Build on Ubuntu 24.04 x86_64

Use Node.js 20+, Python 3.11+, npm, and an internet connection for the first dependency install. A compatible Python and npm wheel/package cache can be used for offline builds.

```bash
./scripts/install-dependencies.sh
./scripts/build-desktop.sh
```

The build runs Next.js production build, PyInstaller, and Electron Builder, then checks the expected `.deb` and AppImage files exist and writes SHA256 checksums. Build on the target Linux architecture. The Windows development host cannot produce or validate Linux desktop artifacts.

## Runtime design

- Electron starts only the backend and Next.js child processes it owns and stops them on exit. It never stops Ollama.
- Electron uses context isolation, a sandboxed renderer, disabled Node integration, and a minimal preload bridge.
- Services bind to loopback. FastAPI uses port 8000 and the Next.js server uses port 3000.
- SQLite and logs live under the current user's app data/state directories. The application runs without root.
- Hardware commands continue to use the backend's fixed allowlist and timeouts.
- The UI reports local Ollama/model readiness through existing backend status endpoints. No cloud model fallback is configured.

## Release checklist

Build and test both artifacts on Ubuntu 24.04: install/remove the `.deb`, launch from the desktop menu, run the AppImage, check local hardware scans, SQLite persistence, Ollama and missing-model behavior, and verify child shutdown. Publish `dist/SHA256SUMS` and release notes with the artifacts. Do not publish until those checks pass.
