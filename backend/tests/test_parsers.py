"""Unit tests for dedicated hardware parsers."""

from __future__ import annotations

import json
import pytest

from app.parsers.cpu_parser import CpuParser
from app.parsers.dmi_parser import DmiParser
from app.parsers.gpu_parser import GpuParser
from app.parsers.memory_parser import MemoryParser
from app.parsers.os_parser import OsParser
from app.parsers.storage_parser import StorageParser


def test_cpu_parser_lscpu_json_and_fallbacks():
    sample_json = json.dumps(
        {
            "lscpu": [
                {"field": "Architecture:", "data": "x86_64"},
                {"field": "CPU(s):", "data": "16"},
                {"field": "Thread(s) per core:", "data": "2"},
                {"field": "Core(s) per socket:", "data": "8"},
                {"field": "Socket(s):", "data": "1"},
                {"field": "Vendor ID:", "data": "AuthenticAMD"},
                {"field": "Model name:", "data": "AMD Ryzen 7 7840HS w/ Radeon 780M Graphics"},
                {"field": "CPU max MHz:", "data": "5137.0000"},
                {"field": "L1d cache:", "data": "256 KiB"},
                {"field": "L2 cache:", "data": "8 MiB"},
                {"field": "L3 cache:", "data": "16 MiB"},
                {"field": "Virtualization:", "data": "AMD-V"},
            ]
        }
    )
    cpu = CpuParser.parse_lscpu_json(sample_json)
    assert cpu.overall_status == "verified"
    assert cpu.model.value == "AMD Ryzen 7 7840HS w/ Radeon 780M Graphics"
    assert cpu.physical_cores.value == 8
    assert cpu.logical_cores.value == 16
    assert cpu.max_frequency_mhz.value == 5137.0
    assert cpu.cache_l3.value == "16 MiB"

    text_out = """
Architecture:        x86_64
CPU(s):              8
Thread(s) per core:  2
Core(s) per socket:  4
Socket(s):           1
Vendor ID:           GenuineIntel
Model name:          Intel(R) Core(TM) i7-1165G7 @ 2.80GHz
"""
    cpu_text = CpuParser.parse_lscpu_text(text_out)
    assert cpu_text.physical_cores.value == 4
    assert cpu_text.base_frequency_mhz.value == 2800.0

    proc_cpuinfo = """
processor\t: 0
vendor_id\t: GenuineIntel
model name\t: Intel(R) Core(TM) i5-10210U CPU @ 1.60GHz
cpu MHz\t\t: 2100.000
cache size\t: 6144 KB
physical id\t: 0
core id\t\t: 0

processor\t: 1
vendor_id\t: GenuineIntel
model name\t: Intel(R) Core(TM) i5-10210U CPU @ 1.60GHz
cpu MHz\t\t: 2300.000
cache size\t: 6144 KB
physical id\t: 0
core id\t\t: 1
"""
    cpu_proc = CpuParser.parse_proc_cpuinfo(proc_cpuinfo)
    assert cpu_proc.physical_cores.value == 2
    assert cpu_proc.logical_cores.value == 2
    assert cpu_proc.current_frequency_mhz.value == 2200.0


def test_cpu_parser_rejects_malformed_json():
    with pytest.raises(ValueError):
        CpuParser.parse_lscpu_json('{"wrong": []}')


def test_memory_parsers_distinguish_os_available_and_physical_slots():
    free_out = """
               total        used        free      shared  buff/cache   available
Mem:     16453640192  6234120192  4123451392   512000000  6096068608  9500000000
Swap:     2147479552           0  2147479552
"""
    summary = MemoryParser.parse_free_bytes(free_out)
    assert summary.total_bytes.value == 16453640192
    assert summary.available_bytes.value == 9500000000

    meminfo = """
MemTotal:       16384000 kB
MemFree:         4000000 kB
MemAvailable:    9000000 kB
Buffers:          500000 kB
Cached:          2500000 kB
SwapTotal:       2097152 kB
SwapFree:        2097152 kB
"""
    mi = MemoryParser.parse_proc_meminfo(meminfo)
    assert mi.total_bytes.value == 16384000 * 1024
    assert mi.available_bytes.value == 9000000 * 1024

    dmidecode_ram = """
Handle 0x0010, DMI type 16, 23 bytes
Physical Memory Array
\tLocation: System Board Or Motherboard
\tMaximum Capacity: 64 GB
\tNumber Of Devices: 2

Handle 0x0011, DMI type 17, 92 bytes
Memory Device
\tSize: 16 GB
\tForm Factor: SODIMM
\tLocator: DIMM A
\tBank Locator: BANK 0
\tType: DDR5
\tSpeed: 4800 MT/s
\tManufacturer: Crucial
\tPart Number: CT16G48C40S5

Handle 0x0012, DMI type 17, 92 bytes
Memory Device
\tSize: No Module Installed
\tForm Factor: Unknown
\tLocator: DIMM B
\tBank Locator: BANK 1
\tType: Unknown
"""
    topo = MemoryParser.parse_dmidecode_memory(dmidecode_ram)
    assert topo.total_slots.value == 2
    assert topo.occupied_slots.value == 1
    assert topo.available_slots.value == 1
    assert topo.max_capacity_bytes.value == 64 * (1024**3)
    assert topo.upgradeable.value is True
    assert topo.modules[0].memory_type.value == "DDR5"
    assert topo.modules[0].form_factor.value == "SODIMM"
    assert topo.modules[1].populated is False


def test_memory_topology_soldered_not_upgradeable():
    dmidecode_soldered = """
Handle 0x0010, DMI type 16, 23 bytes
Physical Memory Array
\tMaximum Capacity: 16 GB
\tNumber Of Devices: 1

Handle 0x0011, DMI type 17, 92 bytes
Memory Device
\tSize: 16 GB
\tForm Factor: Row Of Chips
\tLocator: OnBoard
\tType: LPDDR5
\tSpeed: 6400 MT/s
"""
    topo = MemoryParser.parse_dmidecode_memory(dmidecode_soldered)
    assert topo.upgradeable.value is False
    assert "soldered" in (topo.upgrade_notes.value or "").lower()


def test_gpu_parser_integrated_and_discrete_never_invents_vram():
    vmm = """
Slot:\t00:02.0
Class:\tVGA compatible controller [0300]
Vendor:\tIntel Corporation [8086]
Device:\tAlder Lake-P Integrated Graphics Controller [46a6]

Slot:\t01:00.0
Class:\t3D controller [0302]
Vendor:\tNVIDIA Corporation [10de]
Device:\tGA107M [GeForce RTX 3050 Mobile] [25a2]
"""
    nnk = """
00:02.0 VGA compatible controller [0300]: Intel Corporation Device [8086:46a6]
\tKernel driver in use: i915
01:00.0 3D controller [0302]: NVIDIA Corporation Device [10de:25a2]
\tKernel driver in use: nvidia
"""
    nv_smi = "0, NVIDIA GeForce RTX 3050 Laptop GPU, 550.54.14, 4096, 44, 00000000:01:00.0"

    gpu_info = GpuParser.build_gpu_info(vmm, nnk, nv_smi)
    assert gpu_info.total_gpus.value == 2
    igpu, dgpu = gpu_info.devices
    assert igpu.classification.value == "integrated"
    assert igpu.vram_total_mb.value is None
    assert igpu.vram_total_mb.status == "unavailable"
    assert dgpu.classification.value == "discrete"
    assert dgpu.vram_total_mb.value == 4096
    assert dgpu.vram_total_mb.status == "verified"
    assert dgpu.driver_version.value == "550.54.14"


def test_storage_parser_lsblk_json_ignores_loop_and_classifies_drives():
    lsblk_json = json.dumps(
        {
            "blockdevices": [
                {
                    "name": "loop0",
                    "path": "/dev/loop0",
                    "size": 104857600,
                    "type": "loop",
                    "rota": False,
                    "rm": False,
                },
                {
                    "name": "nvme0n1",
                    "path": "/dev/nvme0n1",
                    "model": "Samsung SSD 980 PRO 1TB",
                    "size": 1000204886016,
                    "type": "disk",
                    "rota": False,
                    "tran": "nvme",
                    "rm": False,
                    "children": [
                        {
                            "name": "nvme0n1p1",
                            "path": "/dev/nvme0n1p1",
                            "size": 536870912,
                            "fstype": "vfat",
                            "mountpoints": ["/boot/efi"],
                        },
                        {
                            "name": "nvme0n1p2",
                            "path": "/dev/nvme0n1p2",
                            "size": 999666966528,
                            "fstype": "ext4",
                            "mountpoints": ["/"],
                        },
                    ],
                },
                {
                    "name": "sda",
                    "path": "/dev/sda",
                    "model": "ST1000LM048",
                    "size": 1000204886016,
                    "type": "disk",
                    "rota": True,
                    "tran": "sata",
                    "rm": False,
                    "children": [],
                },
            ]
        }
    )
    storage = StorageParser.parse_lsblk_json(lsblk_json)
    assert storage.device_count.value == 2
    assert storage.devices[0].device_type.value == "nvme"
    assert storage.devices[0].mount_points == ["/boot/efi", "/"]
    assert storage.devices[1].device_type.value == "hdd"


def test_dmi_and_os_parsers():
    mb = DmiParser.parse_motherboard_from_sysfs(
        {
            "board_vendor": "LENOVO",
            "board_name": "21HMCTO1WW",
            "board_version": "SDK0T76461 WIN",
            "sys_vendor": "LENOVO",
            "product_name": "ThinkPad X1 Carbon Gen 11",
            "chassis_type": "10",
        }
    )
    assert mb.manufacturer.value == "LENOVO"
    assert mb.chassis_type.value == "Notebook"

    bios = DmiParser.parse_bios_from_sysfs(
        {
            "bios_vendor": "LENOVO",
            "bios_version": "N3XET50W (1.25 )",
            "bios_date": "01/25/2024",
        },
        uefi_boot=True,
    )
    assert bios.uefi_boot.value is True

    os_info = OsParser.build_os_info(
        os_release_text='PRETTY_NAME="Ubuntu 24.04.1 LTS"\nVERSION_ID="24.04"\nID=ubuntu\n',
        uptime_text="12345.67 98765.43\n",
    )
    assert os_info.distro_name.value == "Ubuntu 24.04.1 LTS"
    assert os_info.uptime_seconds.value == 12345.67
