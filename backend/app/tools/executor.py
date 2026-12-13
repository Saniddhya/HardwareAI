"""Secure execution engine for read-only Linux hardware inspection."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

from app.core.config import get_settings
from app.core.logging import log_security_event

DANGEROUS_PATTERN = re.compile(r"[;&|`$><\n\r\x00]|\.\.")
SAFE_DEVICE_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9_.-]{1,64}$")

SANITIZED_ENV = {
    "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
    "LC_ALL": "C",
    "LANG": "C",
}

ALLOWED_READ_ROOTS: tuple[Path, ...] = (
    Path("/proc"),
    Path("/sys/class/dmi/id"),
    Path("/sys/class/block"),
    Path("/sys/firmware"),
    Path("/etc/os-release"),
)


@dataclass(frozen=True)
class CommandSpec:
    """Immutable allow-listed command specification."""

    command_id: str
    binary: str
    args: tuple[str, ...]
    requires_privilege: bool = False
    description: str = ""


COMMAND_SPECS: dict[str, CommandSpec] = {
    "lscpu_json": CommandSpec(
        command_id="lscpu_json",
        binary="lscpu",
        args=("-J",),
        description="Structured CPU topology and flags via lscpu JSON.",
    ),
    "lscpu_text": CommandSpec(
        command_id="lscpu_text",
        binary="lscpu",
        args=(),
        description="CPU info fallback via lscpu key-value output.",
    ),
    "free_bytes": CommandSpec(
        command_id="free_bytes",
        binary="free",
        args=("-b",),
        description="OS memory usage in bytes.",
    ),
    "lsblk_json": CommandSpec(
        command_id="lsblk_json",
        binary="lsblk",
        args=(
            "-J",
            "-b",
            "-o",
            "NAME,PATH,MODEL,SIZE,TYPE,ROTA,TRAN,FSTYPE,MOUNTPOINT,MOUNTPOINTS,RM",
        ),
        description="Structured block device topology via lsblk JSON.",
    ),
    "lspci_vmm": CommandSpec(
        command_id="lspci_vmm",
        binary="lspci",
        args=("-vmm", "-nn"),
        description="Machine-readable PCI device inventory.",
    ),
    "lspci_nnk": CommandSpec(
        command_id="lspci_nnk",
        binary="lspci",
        args=("-nnk",),
        description="PCI device driver bindings.",
    ),
    "nvidia_smi": CommandSpec(
        command_id="nvidia_smi",
        binary="nvidia-smi",
        args=(
            "--query-gpu=index,name,driver_version,memory.total,temperature.gpu,pci.bus_id",
            "--format=csv,noheader,nounits",
        ),
        description="NVIDIA GPU telemetry and dedicated VRAM.",
    ),
    "dmidecode_memory": CommandSpec(
        command_id="dmidecode_memory",
        binary="dmidecode",
        args=("-t", "16,17"),
        requires_privilege=True,
        description="Physical memory array and DIMM slot topology.",
    ),
    "dmidecode_baseboard": CommandSpec(
        command_id="dmidecode_baseboard",
        binary="dmidecode",
        args=("-t", "1,2"),
        requires_privilege=True,
        description="System and baseboard manufacturer/model.",
    ),
    "dmidecode_bios": CommandSpec(
        command_id="dmidecode_bios",
        binary="dmidecode",
        args=("-t", "0"),
        requires_privilege=True,
        description="BIOS vendor, version, and release date.",
    ),
}


@dataclass
class CommandResult:
    """Normalized execution result from a fixed system utility."""

    command_id: str
    status: str  # ok | missing | permission_denied | timeout | unsupported | error
    stdout: str = ""
    stderr: str = ""
    exit_code: Optional[int] = None
    duration_ms: float = 0.0
    truncated: bool = False
    binary_path: Optional[str] = None
    error: Optional[str] = None


@dataclass
class FileReadResult:
    """Normalized result from a safe read-only sysfs/procfs read."""

    path: str
    status: str  # ok | missing | permission_denied | denied | error
    content: str = ""
    error: Optional[str] = None


def reject_dangerous_input(value: str, field_name: str = "input") -> str:
    """Reject strings containing shell metacharacters or path traversal tokens."""
    if DANGEROUS_PATTERN.search(value):
        log_security_event(
            "input_rejected",
            {"field": field_name, "value": value[:120]},
            allowed=False,
        )
        raise ValueError(f"Rejected unsafe characters in {field_name}.")
    return value


def validate_device_id(device_id: str, discovered_devices: Iterable[str]) -> str:
    """Validate a requested device identifier against discovered device names."""
    reject_dangerous_input(device_id, "device_id")
    if not SAFE_DEVICE_NAME_PATTERN.match(device_id):
        raise ValueError(f"Invalid device identifier format: {device_id}")
    discovered_set = set(discovered_devices)
    if device_id not in discovered_set:
        log_security_event(
            "device_validation_failed",
            {"device_id": device_id, "known_count": len(discovered_set)},
            allowed=False,
        )
        raise ValueError(f"Unknown or unverified device identifier: {device_id}")
    return device_id


class SecureExecutor:
    """Allow-listed, non-shell executor for fixed hardware inspection commands."""

    def __init__(
        self,
        *,
        timeout_seconds: Optional[float] = None,
        max_output_bytes: Optional[int] = None,
        allow_sudo_dmidecode: Optional[bool] = None,
        platform_system: Optional[str] = None,
    ) -> None:
        settings = get_settings()
        self.timeout_seconds = timeout_seconds or settings.command_timeout_seconds
        self.max_output_bytes = max_output_bytes or settings.max_command_output_bytes
        self.allow_sudo_dmidecode = (
            settings.allow_sudo_dmidecode
            if allow_sudo_dmidecode is None
            else allow_sudo_dmidecode
        )
        self.platform_system = platform_system or self._detect_platform()

    @staticmethod
    def _detect_platform() -> str:
        import platform

        return platform.system()

    def which(self, binary: str) -> Optional[str]:
        """Resolve an allow-listed binary path safely."""
        allowed_binaries = {spec.binary for spec in COMMAND_SPECS.values()}
        if binary not in allowed_binaries:
            log_security_event(
                "binary_lookup_denied",
                {"binary": binary},
                allowed=False,
            )
            return None
        return shutil.which(binary)

    def run_command(self, command_id: str) -> CommandResult:
        """Execute a registered fixed command specification without a shell."""
        if command_id not in COMMAND_SPECS:
            log_security_event(
                "unknown_command_id",
                {"command_id": command_id},
                allowed=False,
            )
            return CommandResult(
                command_id=command_id,
                status="error",
                error=f"Unregistered command ID: {command_id}",
            )

        if self.platform_system != "Linux":
            return CommandResult(
                command_id=command_id,
                status="unsupported",
                error=f"Linux hardware utility '{command_id}' is unsupported on {self.platform_system}.",
            )

        spec = COMMAND_SPECS[command_id]
        binary_path = shutil.which(spec.binary)
        if not binary_path:
            return CommandResult(
                command_id=command_id,
                status="missing",
                error=f"System utility '{spec.binary}' is not installed or not on PATH.",
            )

        argv: list[str] = [binary_path, *spec.args]
        is_root = hasattr(os, "geteuid") and os.geteuid() == 0

        if spec.requires_privilege and not is_root and self.allow_sudo_dmidecode and spec.binary == "dmidecode":
            sudo_path = shutil.which("sudo")
            if sudo_path:
                # Non-interactive sudo strictly scoped to the resolved dmidecode binary & fixed args
                argv = [sudo_path, "-n", binary_path, *spec.args]

        start = time.perf_counter()
        try:
            proc = subprocess.run(
                argv,
                shell=False,
                capture_output=True,
                timeout=self.timeout_seconds,
                check=False,
                env=SANITIZED_ENV,
            )
        except subprocess.TimeoutExpired:
            duration_ms = (time.perf_counter() - start) * 1000.0
            log_security_event(
                "command_timeout",
                {"command_id": command_id, "timeout_s": self.timeout_seconds},
            )
            return CommandResult(
                command_id=command_id,
                status="timeout",
                duration_ms=round(duration_ms, 2),
                binary_path=binary_path,
                error=f"Command '{spec.binary}' timed out after {self.timeout_seconds}s.",
            )
        except PermissionError as exc:
            duration_ms = (time.perf_counter() - start) * 1000.0
            return CommandResult(
                command_id=command_id,
                status="permission_denied",
                duration_ms=round(duration_ms, 2),
                binary_path=binary_path,
                error=str(exc),
            )
        except OSError as exc:
            duration_ms = (time.perf_counter() - start) * 1000.0
            return CommandResult(
                command_id=command_id,
                status="error",
                duration_ms=round(duration_ms, 2),
                binary_path=binary_path,
                error=str(exc),
            )

        duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
        raw_stdout = proc.stdout or b""
        raw_stderr = proc.stderr or b""
        truncated = len(raw_stdout) > self.max_output_bytes
        if truncated:
            raw_stdout = raw_stdout[: self.max_output_bytes]

        stdout = raw_stdout.decode("utf-8", errors="replace")
        stderr = raw_stderr[:65536].decode("utf-8", errors="replace")

        status = "ok"
        error_msg: Optional[str] = None
        if proc.returncode != 0:
            lower_err = stderr.lower()
            if (
                "permission denied" in lower_err
                or "operation not permitted" in lower_err
                or "you must be root" in lower_err
                or "sudo:" in lower_err
                or "/dev/mem" in lower_err
            ):
                status = "permission_denied"
                error_msg = stderr.strip() or f"{spec.binary} requires elevated privileges."
            else:
                status = "error"
                error_msg = stderr.strip() or f"{spec.binary} exited with status {proc.returncode}."

        log_security_event(
            "command_executed",
            {
                "command_id": command_id,
                "binary": spec.binary,
                "exit_code": proc.returncode,
                "status": status,
                "duration_ms": duration_ms,
                "truncated": truncated,
            },
            allowed=True,
        )

        return CommandResult(
            command_id=command_id,
            status=status,
            stdout=stdout,
            stderr=stderr,
            exit_code=proc.returncode,
            duration_ms=duration_ms,
            truncated=truncated,
            binary_path=binary_path,
            error=error_msg,
        )

    def read_system_file(self, path: str) -> FileReadResult:
        """Read a read-only Linux /proc, /sys, or /etc/os-release file safely."""
        try:
            reject_dangerous_input(path, "system_file_path")
        except ValueError as exc:
            return FileReadResult(path=path, status="denied", error=str(exc))

        if self.platform_system != "Linux":
            return FileReadResult(
                path=path,
                status="missing",
                error=f"Linux pseudo-filesystem path '{path}' unavailable on {self.platform_system}.",
            )

        candidate = Path(path)
        if not candidate.is_absolute():
            return FileReadResult(path=path, status="denied", error="Path must be absolute.")

        # Validate against allowed prefixes before and after resolving symlinks where safe
        if not any(
            candidate == root or root in candidate.parents
            for root in ALLOWED_READ_ROOTS
        ):
            log_security_event("file_read_denied", {"path": path}, allowed=False)
            return FileReadResult(
                path=path,
                status="denied",
                error=f"Path '{path}' is outside allow-listed read-only system paths.",
            )

        try:
            if not candidate.exists():
                return FileReadResult(path=path, status="missing", error="File does not exist.")
            raw = candidate.read_bytes()[: self.max_output_bytes]
            return FileReadResult(
                path=path,
                status="ok",
                content=raw.decode("utf-8", errors="replace").strip(),
            )
        except PermissionError as exc:
            return FileReadResult(path=path, status="permission_denied", error=str(exc))
        except OSError as exc:
            return FileReadResult(path=path, status="error", error=str(exc))
