# Desktop security notes

The Electron renderer has context isolation, sandboxing, and no Node integration. The preload exposes only app name/version and an About dialog. Navigation is restricted to the local UI; external HTTPS windows are handed to the system browser. FastAPI and Next.js bind to IPv4 loopback. The existing backend restricts Ollama to loopback in offline strict mode, and hardware execution uses predefined command IDs, fixed arguments, `shell=False`, and timeouts.

The backend API is unauthenticated and bound to loopback, as in the existing project. Loopback is not an authorization boundary against other local processes or a hostile browser origin; do not forward these ports or configure a non-loopback bind. CORS is not a substitute for API authentication. Review this boundary before adding network-facing integrations.

Database and logs are kept in user-writable data/state locations. No process is launched as root, and shutdown targets only child processes spawned by this Electron instance. Ollama remains separately managed by the user/system.
