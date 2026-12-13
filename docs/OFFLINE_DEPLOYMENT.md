# Offline Deployment Guide

## Prerequisites (Prepare While Online)

1. Linux distribution (Ubuntu 22.04/24.04, Fedora, Debian, Arch, etc.)
2. Python 3.11+ (compatible down to 3.10), Node.js 18+, npm
3. Linux hardware utilities:
   ```bash
   sudo apt update && sudo apt install -y util-linux pciutils dmidecode procps
   ```
4. Local Ollama and instruction model:
   ```bash
   ollama serve
   ollama pull qwen2.5:7b-instruct
   ```
5. Optional non-root `dmidecode` rule (`/etc/sudoers.d/hardwareai`) if physical RAM slot inspection is needed without running the app as root:
   ```text
   <your-username> ALL=(root) NOPASSWD: /usr/sbin/dmidecode -t 16\,17, /usr/sbin/dmidecode -t 1\,2, /usr/sbin/dmidecode -t 0
   ```
   Then set `HARDWAREAI_ALLOW_SUDO_DMIDECODE=true` in `.env` or Settings.

## Installation & Verification

```bash
./scripts/install.sh
./scripts/offline_check.sh
```

## Running Without Internet

Disable Wi-Fi / disconnect Ethernet, then start locally:

```bash
./scripts/start.sh
```

- Web UI: `http://localhost:3000`
- FastAPI: `http://127.0.0.1:8000`
- Ollama: `http://127.0.0.1:11434`

Stop only HardwareAI processes:

```bash
./scripts/stop.sh
```
