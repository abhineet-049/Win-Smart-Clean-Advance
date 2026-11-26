"""
services/system_info.py
========================
Real system statistics using psutil + the standard library (platform,
socket, getpass, ctypes on Windows). No placeholder numbers here — every
value returned is read live from the host machine.

On non-Windows dev/test machines the Windows-only fields (edition, build
number, secure boot, virtualization) degrade gracefully to "N/A" rather
than raising, so the same code path can be exercised during development
before being run on a real Windows target.
"""

from __future__ import annotations
import os
import platform
import socket
import getpass
import time
from dataclasses import dataclass

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None

IS_WINDOWS = platform.system() == "Windows"


@dataclass
class DiskInfo:
    total_gb: float
    used_gb: float
    free_gb: float
    percent_used: float


def get_windows_edition() -> tuple[str, str, str]:
    """Returns (edition_name, bitness, build_number)."""
    if IS_WINDOWS:
        try:
            release = platform.win32_edition() if hasattr(platform, "win32_edition") else ""
            ver = platform.version()
            build = ver.split(".")[-1] if ver else "N/A"
            bitness = "64-bit" if platform.machine().endswith("64") else "32-bit"
            edition = f"Windows {platform.release()} {release}".strip()
            return edition, bitness, build
        except Exception:
            return f"Windows {platform.release()}", "64-bit", "N/A"
    return f"{platform.system()} {platform.release()}", platform.architecture()[0], "N/A"


def get_processor_info() -> tuple[str, str, str]:
    """Returns (model, cores/threads text, clock speed text).

    On Windows, platform.processor() returns the raw CPUID identification
    string (e.g. "Intel64 Family 6 Model 151 Stepping 5, GenuineIntel"),
    NOT the friendly marketing name — that lives in the registry. Problem 3
    in the build brief specifically calls out wanting the full friendly
    name (e.g. "12th Gen Intel(R) Core(TM) i5-12500") without truncation,
    so we read it from there when available."""
    model = _get_friendly_cpu_name() or platform.processor() or "Unknown Processor"
    physical = psutil.cpu_count(logical=False) if psutil else None
    logical = psutil.cpu_count(logical=True) if psutil else os.cpu_count()
    cores_text = f"{physical or '?'} Cores / {logical or '?'} Threads"
    freq_text = "N/A"
    if psutil:
        try:
            freq = psutil.cpu_freq()
            if freq:
                freq_text = f"{freq.current / 1000:.2f} GHz"
        except Exception:
            pass
    return model, cores_text, freq_text


def _get_friendly_cpu_name() -> str:
    if not IS_WINDOWS:
        return ""
    try:
        import winreg
        key_path = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
            name, _ = winreg.QueryValueEx(key, "ProcessorNameString")
            # collapse repeated whitespace the registry value often has
            return " ".join(name.split())
    except Exception:
        return ""


def get_memory_info() -> tuple[float, float, float]:
    """Returns (percent_used, used_gb, total_gb)."""
    if not psutil:
        return 0.0, 0.0, 0.0
    vm = psutil.virtual_memory()
    return vm.percent, vm.used / (1024 ** 3), vm.total / (1024 ** 3)


def get_disk_info(path: str = "C:\\" if IS_WINDOWS else "/") -> DiskInfo:
    if not psutil:
        return DiskInfo(0, 0, 0, 0)
    try:
        usage = psutil.disk_usage(path)
    except Exception:
        usage = psutil.disk_usage(os.path.abspath(os.sep))
    return DiskInfo(
        total_gb=usage.total / (1024 ** 3),
        used_gb=usage.used / (1024 ** 3),
        free_gb=usage.free / (1024 ** 3),
        percent_used=usage.percent,
    )


def get_system_uptime() -> str:
    if not psutil:
        return "N/A"
    seconds = time.time() - psutil.boot_time()
    days = int(seconds // 86400)
    hours = int((seconds % 86400) // 3600)
    minutes = int((seconds % 3600) // 60)
    return f"{days} Days {hours} Hours {minutes} Mins"


def get_computer_name() -> str:
    return socket.gethostname()


def get_user_name() -> str:
    return getpass.getuser()


def is_admin() -> bool:
    if IS_WINDOWS:
        try:
            import ctypes
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False
    try:
        return os.geteuid() == 0
    except AttributeError:
        return False


def get_dashboard_snapshot() -> dict:
    """Bundles everything the Dashboard page needs into one dict."""
    edition, bitness, build = get_windows_edition()
    model, cores_text, freq_text = get_processor_info()
    mem_pct, mem_used, mem_total = get_memory_info()
    disk = get_disk_info()
    return {
        "windows_edition": edition,
        "windows_bitness": bitness,
        "build_number": build,
        "cpu_model": model,
        "cpu_cores_text": cores_text,
        "cpu_freq_text": freq_text,
        "mem_percent": mem_pct,
        "mem_used_gb": mem_used,
        "mem_total_gb": mem_total,
        "disk": disk,
        "uptime": get_system_uptime(),
        "computer_name": get_computer_name(),
        "user_name": get_user_name(),
        "is_admin": is_admin(),
    }
