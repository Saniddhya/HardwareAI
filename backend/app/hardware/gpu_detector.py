"""GPU detector using lspci and nvidia-smi."""

from __future__ import annotations

from app.parsers.gpu_parser import GpuParser
from app.schemas.hardware import GpuInfo, make_field, utc_now
from app.tools.executor import SecureExecutor


class GpuDetector:
    """Detect integrated and discrete GPUs without fabricating VRAM."""

    def __init__(self, executor: SecureExecutor) -> None:
        self.executor = executor

    def detect(self) -> GpuInfo:
        vmm_res = self.executor.run_command("lspci_vmm")
        if vmm_res.status == "unsupported":
            now = utc_now()
            return GpuInfo(
                devices=[],
                total_gpus=make_field(
                    None,
                    source="lspci / nvidia-smi",
                    status="unsupported",
                    collected_at=now,
                    error=vmm_res.error,
                ),
                collected_at=now,
                overall_status="unsupported",
            )

        nnk_res = self.executor.run_command("lspci_nnk")
        nv_res = self.executor.run_command("nvidia_smi")

        vmm_txt = vmm_res.stdout if vmm_res.status == "ok" else None
        nnk_txt = nnk_res.stdout if nnk_res.status == "ok" else None
        nv_txt = nv_res.stdout if nv_res.status == "ok" else None

        if vmm_txt is None and nv_txt is None:
            now = utc_now()
            err = vmm_res.error or nv_res.error or "No GPU inspection utility succeeded."
            return GpuInfo(
                devices=[],
                total_gpus=make_field(
                    None,
                    source="lspci / nvidia-smi",
                    status="unavailable",
                    collected_at=now,
                    error=err,
                ),
                collected_at=now,
                overall_status="unavailable",
            )

        return GpuParser.build_gpu_info(
            lspci_vmm_text=vmm_txt,
            lspci_nnk_text=nnk_txt,
            nvidia_smi_text=nv_txt,
        )
