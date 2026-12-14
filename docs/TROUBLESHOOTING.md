# Troubleshooting

- **App does not start:** inspect `~/.local/state/hardwareai/backend.log` and the desktop launcher output. Restart after correcting the reported issue.
- **Ollama unavailable:** start the local Ollama service and confirm `ollama list` works. HardwareAI does not own or stop that service.
- **Model missing:** run `ollama pull qwen2.5:7b-instruct`, or configure a locally installed supported model in application settings.
- **No GPU or motherboard fields:** install the relevant Linux driver/utilities. DMI topology may require permissions; HardwareAI intentionally runs unprivileged.
- **Port 8000 or 3000 already in use:** stop the conflicting local service before starting HardwareAI.
- **AppImage fails to launch:** confirm it is executable and the host provides compatible FUSE/Electron libraries; try the Debian package on Ubuntu 24.04.
- **No database writes:** check free space and write permissions under `~/.local/share/hardwareai`.
