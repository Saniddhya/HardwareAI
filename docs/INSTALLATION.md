# Installation

## Debian/Ubuntu

Install the downloaded package:

```bash
sudo apt install ./HardwareAI-1.0.0-amd64.deb
```

Launch **HardwareAI** from the Ubuntu application menu. The application itself runs as your normal user; sudo is used only by apt to install/remove system files.

Install Ollama separately and start its local service. The default model is `qwen2.5:7b-instruct`; download it explicitly with `ollama pull qwen2.5:7b-instruct`. HardwareAI will not install or run Ollama for you and never falls back to a cloud service.

## AppImage

```bash
chmod +x HardwareAI-1.0.0-x86_64.AppImage
./HardwareAI-1.0.0-x86_64.AppImage
```

AppImage desktop integration depends on the desktop environment. Ollama and the model remain external requirements.

## Requirements and limits

Built for Ubuntu 24.04 x86_64. Other distributions may need compatible Electron shared libraries. Hardware queries use available Linux utilities and `/proc`/`/sys`; optional hardware fields can be unavailable without drivers or privileged DMI access. Model performance depends on available RAM/VRAM and CPU/GPU. Model downloads require network and several GB of disk; consult the selected Ollama model's current size before downloading.
