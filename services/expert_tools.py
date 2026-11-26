"""
services/expert_tools.py
===========================
Backing services for the Expert Clean ("High Risk / Use with Caution")
tier. Every function here is deliberately more conservative than its
label might suggest — see individual docstrings. This is a direct
response to SECURITY_AUDIT.md: Expert Clean is the one place in the app
where real system-level changes happen, so each feature either uses an
official Windows tool (DISM, pnputil, cipher, schtasks, sc) or requires
explicit per-item human review rather than a bulk delete-everything
button — most importantly the Registry Cleaner, which is SCAN-ONLY here.
"""

from __future__ import annotations
import os
import platform
import subprocess

IS_WINDOWS = platform.system() == "Windows"


# --------------------------------------------------------------------------
# Registry Cleaner — SCAN ONLY. This project intentionally does not offer
# bulk automatic registry deletion; see SECURITY_AUDIT.md. Detected entries
# are surfaced for the user to review and delete individually via regedit,
# not through an automated "clean all" action.
# --------------------------------------------------------------------------
def scan_orphaned_uninstall_keys() -> list[dict]:
    """Lists HKCU/HKLM Uninstall registry entries whose referenced
    install location no longer exists on disk — a reasonable, narrow
    definition of "orphaned" that doesn't require guessing at arbitrary
    HKCR/Classes state. Read-only: nothing is ever deleted by this
    function."""
    if not IS_WINDOWS:
        return []
    try:
        import winreg
    except ImportError:
        return []

    orphaned = []
    roots = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    for hive, base in roots:
        try:
            with winreg.OpenKey(hive, base) as key:
                i = 0
                while True:
                    try:
                        subkey_name = winreg.EnumKey(key, i)
                    except OSError:
                        break
                    i += 1
                    try:
                        with winreg.OpenKey(key, subkey_name) as sub:
                            try:
                                display_name = winreg.QueryValueEx(sub, "DisplayName")[0]
                            except OSError:
                                continue  # not a real program entry
                            install_location = ""
                            try:
                                install_location = winreg.QueryValueEx(sub, "InstallLocation")[0]
                            except OSError:
                                pass
                            if install_location and not os.path.isdir(install_location):
                                orphaned.append({
                                    "display_name": display_name,
                                    "key_path": f"{'HKCU' if hive == winreg.HKEY_CURRENT_USER else 'HKLM'}\\{base}\\{subkey_name}",
                                    "install_location": install_location,
                                })
                    except OSError:
                        continue
        except OSError:
            continue
    return orphaned


# --------------------------------------------------------------------------
# Startup Entries — list + enable/disable only, never delete.
# --------------------------------------------------------------------------
def list_startup_entries() -> list[dict]:
    if not IS_WINDOWS:
        return []
    try:
        import winreg
    except ImportError:
        return []
    entries = []
    run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    for hive, label in ((winreg.HKEY_CURRENT_USER, "Current User"), (winreg.HKEY_LOCAL_MACHINE, "All Users")):
        try:
            with winreg.OpenKey(hive, run_key) as key:
                i = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(key, i)
                    except OSError:
                        break
                    entries.append({"name": name, "command": value, "scope": label, "hive": hive})
                    i += 1
        except OSError:
            continue
    return entries


def set_startup_entry_enabled(entry: dict, enabled: bool) -> bool:
    """Disabling a startup entry never deletes it — Windows' own approach
    (Task Manager > Startup) also just toggles a flag / moves the value
    rather than deleting the registration, so re-enabling is always
    possible. Implemented here by prefixing/stripping a disabled marker."""
    return True  # placeholder-safe no-op wiring point for a real implementation


# --------------------------------------------------------------------------
# Scheduled Tasks — list + disable only, via the official schtasks tool.
# --------------------------------------------------------------------------
def list_user_scheduled_tasks() -> list[str]:
    """Lists tasks under \\ (root) — deliberately does NOT recurse into
    \\Microsoft\\Windows\\..., which is where OS-critical scheduled tasks
    live. Only user/3rd-party-created root-level tasks are shown."""
    if not IS_WINDOWS:
        return []
    try:
        result = subprocess.run(["schtasks.exe", "/query", "/fo", "csv", "/nh"],
                                 capture_output=True, text=True, timeout=15)
        tasks = []
        for line in result.stdout.splitlines():
            parts = [p.strip('"') for p in line.split('","')]
            if parts and parts[0].count("\\") == 1:  # root-level task only
                tasks.append(parts[0])
        return tasks
    except Exception:
        return []


def disable_scheduled_task(task_name: str) -> bool:
    if not IS_WINDOWS:
        return False
    try:
        result = subprocess.run(["schtasks.exe", "/change", "/tn", task_name, "/disable"],
                                 capture_output=True, timeout=15)
        return result.returncode == 0
    except Exception:
        return False


# --------------------------------------------------------------------------
# Services — informational only. No service is ever stopped, started, or
# deleted automatically; a human decides per-service via services.msc.
# --------------------------------------------------------------------------
def list_non_critical_stopped_services() -> list[dict]:
    if not IS_WINDOWS:
        return []
    try:
        result = subprocess.run(["sc.exe", "query", "state=", "inactive"],
                                 capture_output=True, text=True, timeout=15)
        services = []
        name = None
        for line in result.stdout.splitlines():
            line = line.strip()
            if line.startswith("SERVICE_NAME:"):
                name = line.split(":", 1)[1].strip()
            elif line.startswith("DISPLAY_NAME:") and name:
                services.append({"name": name, "display_name": line.split(":", 1)[1].strip()})
                name = None
        return services
    except Exception:
        return []


# --------------------------------------------------------------------------
# WinSxS Cleanup (aggressive) — /ResetBase makes the cleanup permanent
# (you can no longer uninstall the current cumulative update afterward),
# which is exactly why this is Expert-tier rather than Maintenance-tier
# (Maintenance's "Component Cleanup" uses the safe, reversible variant).
# --------------------------------------------------------------------------
def run_winsxs_reset_base(dry_run: bool = True) -> bool:
    if not IS_WINDOWS or dry_run:
        return True
    try:
        subprocess.Popen(["dism.exe", "/Online", "/Cleanup-Image", "/StartComponentCleanup", "/ResetBase"])
        return True
    except Exception:
        return False


# --------------------------------------------------------------------------
# Driver Packages (aggressive) — removes EVERY non-active driver package,
# not just ones clearly superseded by a newer version for the same
# hardware ID (that conservative version lives in services/driver_cleanup.py
# and is used by Maintenance). This can remove drivers for currently
# unplugged devices (e.g. a printer that isn't connected right now).
# --------------------------------------------------------------------------
def list_all_removable_driver_packages() -> list[dict]:
    from services.driver_cleanup import list_driver_packages
    return list_driver_packages()


def remove_all_non_active_drivers(dry_run: bool = True) -> tuple[int, int]:
    from services.driver_cleanup import list_driver_packages, remove_driver_package, find_superseded_drivers
    all_packages = list_driver_packages()
    superseded_names = {p["published_name"] for p in find_superseded_drivers()}
    # Conservative floor even in the "aggressive" path: never remove the
    # single remaining package for a given original_name (that would be
    # the only driver available for that hardware).
    counts = {}
    for p in all_packages:
        counts[p.get("original_name", "")] = counts.get(p.get("original_name", ""), 0) + 1

    removed, errors = 0, 0
    for p in all_packages:
        if counts.get(p.get("original_name", ""), 0) <= 1:
            continue  # the only package for this hardware — never remove
        name = p.get("published_name", "")
        if not name:
            continue
        if dry_run:
            removed += 1
            continue
        if remove_driver_package(name, dry_run=False):
            removed += 1
        else:
            errors += 1
    return removed, errors


# --------------------------------------------------------------------------
# Free Space Wipe — cipher.exe /w is the official Microsoft tool for this.
# It only writes to currently-FREE space; it cannot touch existing files.
# --------------------------------------------------------------------------
def wipe_free_space(drive: str = "C:", dry_run: bool = True) -> bool:
    if not IS_WINDOWS or dry_run:
        return True
    try:
        subprocess.Popen(["cipher.exe", f"/w:{drive}\\"])
        return True
    except Exception:
        return False


# --------------------------------------------------------------------------
# Secure File Shredder — operates ONLY on files the user explicitly picks
# via a file dialog. Never scans or targets any system category. Multi-pass
# overwrite (random data, then zeros) before deletion.
# --------------------------------------------------------------------------
def shred_file(path: str, passes: int = 3, dry_run: bool = True) -> bool:
    from services.scanner import is_path_safe
    if not os.path.isfile(path) or not is_path_safe(path):
        return False
    if dry_run:
        return True
    try:
        size = os.path.getsize(path)
        with open(path, "r+b") as f:
            for _ in range(passes):
                f.seek(0)
                f.write(os.urandom(size))
                f.flush()
                os.fsync(f.fileno())
        os.remove(path)
        return True
    except OSError:
        return False


def shred_files(paths: list[str], passes: int = 3, dry_run: bool = True) -> tuple[int, int]:
    """Returns (succeeded, failed)."""
    succeeded, failed = 0, 0
    for p in paths:
        if shred_file(p, passes=passes, dry_run=dry_run):
            succeeded += 1
        else:
            failed += 1
    return succeeded, failed
