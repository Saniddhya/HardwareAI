# HardwareAI 1.0.0

Initial Linux desktop packaging for the existing HardwareAI application.

- Electron desktop shell with a locally served Next.js production build.
- Bundled FastAPI backend executable, started and stopped by the desktop process.
- Debian and AppImage targets for Ubuntu 24.04 x86_64.
- SQLite and application logs stored in per-user data/state directories.
- Ollama and model files remain separately installed local requirements.

Release status: packaging implementation prepared; binaries are not yet built or integration verified. Build and complete the checks in `docs/DESKTOP_DEPLOYMENT.md` on Ubuntu 24.04 before publishing.
