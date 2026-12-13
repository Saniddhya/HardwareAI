# HardwareAI Security Architecture

HardwareAI treats the local LLM as an untrusted planner: the model can request predefined read-only tools, but it can never execute arbitrary commands, specify flags, choose executable paths, or modify the filesystem.

## Core Security Controls

1. **Zero Shell Execution (`shell=False`)**
   - `SecureExecutor.run_command()` in `backend/app/tools/executor.py` invokes `subprocess.run(argv, shell=False, ...)` with a sanitized `PATH` and `LC_ALL=C`.
   - Command IDs map to immutable `CommandSpec` definitions (`COMMAND_SPECS`). Neither the user nor the LLM can supply raw command strings or flags.

2. **Fixed 10-Tool Registry (`ToolRegistry`)**
   - Only `get_cpu_info`, `get_memory_summary`, `get_memory_topology`, `get_gpu_info`, `get_storage_info`, `get_motherboard_info`, `get_bios_info`, `get_os_info`, `get_system_overview`, and `get_hardware_capabilities` are registered.
   - Unknown tool names return `status="denied"` and are written to `logs/security_audit.log`.

3. **Strict Argument & Injection Validation**
   - All tool argument schemas set `ConfigDict(extra="forbid")`.
   - `reject_dangerous_input()` blocks `;`, `&`, `|`, `` ` ``, `$`, `>`, `<`, `\r`, `\n`, `\x00`, and `..`.
   - `get_storage_info(device_name=...)` calls `validate_device_id()` against actually discovered block devices.

4. **Read-Only Sysfs/Procfs Allow-List**
   - `SecureExecutor.read_system_file()` only reads absolute paths under `/proc`, `/sys/class/dmi/id`, `/sys/class/block`, `/sys/firmware`, or `/etc/os-release`.

5. **Resource Bounds**
   - Every subprocess enforces `command_timeout_seconds` (default `5.0s`) and truncates stdout at `max_command_output_bytes` (default `1 MiB`).

6. **Privilege Minimization**
   - HardwareAI runs as a normal unprivileged user.
   - `/proc/cpuinfo`, `/proc/meminfo`, `/proc/uptime`, `/etc/os-release`, `lscpu`, `lsblk`, `lspci`, `free`, and `/sys/class/dmi/id/*` work without root.
   - `dmidecode -t 16,17` (physical DIMM slots & motherboard max RAM) requires root/DMI permissions. When unavailable, `MemoryDetector.detect_topology()` reports `permission_denied` cleanly rather than running the web server as root. Optionally, an administrator may configure a narrowly scoped passwordless `sudoers` rule for `/usr/sbin/dmidecode -t 16,17` and enable `HARDWAREAI_ALLOW_SUDO_DMIDECODE=true`.

7. **Strict Offline Endpoint Policy**
   - When `offline_strict=true`, `Settings.ensure_local_only()` and `OllamaClient._validate_local_endpoint()` reject any non-loopback LLM endpoint.
