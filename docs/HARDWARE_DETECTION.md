# Hardware Detection & Parsing Specification

Every detected property uses `HardwareField[T]` (`value`, `unit`, `source`, `status`, `collected_at`, `error`). Possible statuses are `verified`, `unavailable`, `permission_denied`, `unsupported`, `error`, and `partial`.

## Subsystem Matrix

| Subsystem | Primary Source | Fallback Chain | Privilege Notes |
| --- | --- | --- | --- |
| **CPU** | `lscpu -J` (JSON) | `lscpu` text -> `/proc/cpuinfo` | Unprivileged |
| **RAM Summary (OS)** | `/proc/meminfo` | `free -b` | Unprivileged; never confused with physical upgradeability |
| **RAM Topology (Physical)** | `dmidecode -t 16,17` | None (returns `permission_denied` if blocked) | Requires root or scoped `sudo -n dmidecode` |
| **GPU** | `lspci -vmm -nn` + `lspci -nnk` + `nvidia-smi` | Partial data from whichever utility succeeds | Unprivileged; dedicated VRAM never guessed from system RAM |
| **Storage** | `lsblk -J -b -o ...` | None | Unprivileged; filters out virtual `loop`/`ram`/`zram` devices |
| **Motherboard & BIOS** | `/sys/class/dmi/id/*` + `/sys/firmware/efi` | `dmidecode -t 1,2` / `dmidecode -t 0` | Sysfs usually readable unprivileged |
| **OS** | `/etc/os-release` + `/proc/uptime` + `platform.uname()` | `platform.uname()` | Works on Linux and reports partial OS info on non-Linux hosts |

## Critical Engineering Safeguards

- **RAM Summary vs Physical Topology:** `available_bytes` from `/proc/meminfo` is current free/reclaimable OS memory, NOT upgradeable RAM. Maximum supported capacity comes strictly from `dmidecode` Physical Memory Array (`Maximum Capacity`). Soldered modules (`Row Of Chips` / `On Board`) with `0` empty slots mark `upgradeable=false`.
- **GPU VRAM Honesty:** Integrated GPUs (e.g., Intel Iris Xe, AMD Radeon APU) use shared system RAM; `lspci` does not expose dedicated VRAM, so `vram_total_mb` is marked `unavailable` unless `nvidia-smi` reports actual dedicated VRAM.
- **Non-Linux Hosts:** On Windows/macOS, `SecureExecutor` marks Linux-only utilities `unsupported` without crashing or fabricating data.
