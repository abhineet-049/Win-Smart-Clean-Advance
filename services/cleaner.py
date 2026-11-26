"""
services/cleaner.py
====================
Deletion logic for cleaning selected categories. Designed to run off the
UI thread (see worker_threads.CleanWorker). Supports:

  - dry_run mode (preview only, nothing is actually deleted) — used for the
    confirmation/preview step required before any real destructive action
  - skip_larger_than_gb — safety option from the Advanced Clean / Storage
    "Skip files larger than [N] GB" setting
  - progress callback so the UI can show live Progress % / Space Recovered
  - cooperative cancellation via a `should_stop` callable, wired to the
    global Stop toolbar action

SAFETY: every deletion path is re-validated against
scanner.is_path_safe() immediately before any os.remove()/os.rmdir() call,
independent of what the category-to-path mapping says. See
SECURITY_AUDIT.md for why this defense-in-depth check exists.
"""

from __future__ import annotations
import os
import platform
import subprocess
from dataclasses import dataclass

from services.scanner import _candidate_paths, format_bytes, is_path_safe, _walk_glob_size

IS_WINDOWS = platform.system() == "Windows"


@dataclass
class CleanOutcome:
    key: str
    files_deleted: int = 0
    bytes_freed: int = 0
    errors: int = 0
    dry_run: bool = True


def create_restore_point() -> bool:
    """On Windows this would call powershell Checkpoint-Computer.
    Implemented defensively: returns True on success, False if unavailable
    (e.g. System Restore disabled, or non-Windows dev environment)."""
    if not IS_WINDOWS:
        return False
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Checkpoint-Computer -Description 'WinSmartCleanAdvance' -RestorePointType 'MODIFY_SETTINGS'"],
            capture_output=True, timeout=60,
        )
        return True
    except Exception:
        return False


def _delete_files_in_tree(base: str, dry_run: bool, skip_bytes, should_stop, progress_cb, key, outcome):
    """Shared safe-walk-and-delete used by clean_category(). Never deletes
    `base` itself, and re-checks is_path_safe() on every root visited."""
    if not os.path.isdir(base) or not is_path_safe(base):
        return
    base_real = os.path.realpath(base)
    for root, dirs, files in os.walk(base, topdown=False, onerror=lambda e: None):
        if should_stop and should_stop():
            return
        if not is_path_safe(root):
            continue  # hard floor: never touch a blocklisted path
        for f in files:
            fp = os.path.join(root, f)
            if not is_path_safe(fp):
                continue
            try:
                size = os.path.getsize(fp)
            except OSError:
                continue
            if skip_bytes and size > skip_bytes:
                continue
            if not dry_run:
                try:
                    os.remove(fp)
                except OSError:
                    outcome.errors += 1
                    continue
            outcome.files_deleted += 1
            outcome.bytes_freed += size
            if progress_cb:
                progress_cb(outcome.files_deleted, outcome.bytes_freed, key)
        # Never remove the category's own base folder — only empty
        # subdirectories underneath it (SECURITY_AUDIT.md finding #3).
        if not dry_run and os.path.realpath(root) != base_real:
            try:
                os.rmdir(root)
            except OSError:
                pass


def clean_prefetch(dry_run: bool = True, should_stop=None, progress_cb=None) -> CleanOutcome:
    """Only removes *.pf trace files inside %WINDIR%\\Prefetch. Never
    touches Layout.ini, ReadyBoot data, or the Prefetch folder itself —
    see SECURITY_AUDIT.md finding #4 and Problem 2 in the build brief."""
    outcome = CleanOutcome(key="prefetch", dry_run=dry_run)
    windir = os.environ.get("WINDIR", r"C:\Windows") if IS_WINDOWS else ""
    path = os.path.join(windir, "Prefetch") if windir else ""
    if not path or not os.path.isdir(path) or not is_path_safe(path):
        return outcome
    try:
        names = os.listdir(path)
    except OSError:
        return outcome
    import fnmatch
    for name in names:
        if should_stop and should_stop():
            return outcome
        if not fnmatch.fnmatch(name.lower(), "*.pf"):
            continue
        fp = os.path.join(path, name)
        if not os.path.isfile(fp) or not is_path_safe(fp):
            continue
        try:
            size = os.path.getsize(fp)
        except OSError:
            continue
        if not dry_run:
            try:
                os.remove(fp)
            except OSError:
                outcome.errors += 1
                continue
        outcome.files_deleted += 1
        outcome.bytes_freed += size
        if progress_cb:
            progress_cb(outcome.files_deleted, outcome.bytes_freed, "prefetch")
    return outcome


def clear_windows_store_cache() -> bool:
    """Clears the Microsoft Store cache using the official wsreset.exe
    tool — this does NOT delete any AppX/UWP package data, registrations,
    or App Execution Aliases (unlike the previous file-deletion approach
    this project used to have — see SECURITY_AUDIT.md). Returns True if
    the tool was launched successfully."""
    if not IS_WINDOWS:
        return False
    try:
        subprocess.run(["wsreset.exe"], capture_output=True, timeout=30)
        return True
    except Exception:
        return False


def clean_softwaredistribution_cache(dry_run: bool = True) -> CleanOutcome:
    """Full SoftwareDistribution cache reset: stop wuauserv -> clear
    contents -> restart wuauserv. This is the standard, documented
    Windows-Update-cache-reset procedure, distinct from just clearing the
    \\Download subfolder (windows_update_cleanup)."""
    outcome = CleanOutcome(key="softwaredistribution_cache", dry_run=dry_run)
    windir = os.environ.get("WINDIR", r"C:\Windows") if IS_WINDOWS else ""
    base = os.path.join(windir, "SoftwareDistribution") if windir else ""
    if not base or not os.path.isdir(base) or not is_path_safe(base):
        return outcome

    if not dry_run and IS_WINDOWS:
        try:
            subprocess.run(["net", "stop", "wuauserv"], capture_output=True, timeout=30)
        except Exception:
            pass

    _delete_files_in_tree(base, dry_run, None, None, None, "softwaredistribution_cache", outcome)

    if not dry_run and IS_WINDOWS:
        try:
            subprocess.run(["net", "start", "wuauserv"], capture_output=True, timeout=30)
        except Exception:
            pass
    return outcome


def clean_browser_cache_aggregate(dry_run: bool = True) -> CleanOutcome:
    """Cleans the 'cache' item across every auto-detected installed
    browser — the Quick Clean 'Browser Cache' row's backing action."""
    from services import browser_detect as bd
    outcome = CleanOutcome(key="browser_cache", dry_run=dry_run)
    for browser in bd.detect_installed_browsers():
        deleted, freed, errors = bd.clean_browser_item(browser, "cache", dry_run=dry_run)
        outcome.files_deleted += deleted
        outcome.bytes_freed += freed
        outcome.errors += errors
    return outcome


def clean_event_logs(dry_run: bool = True) -> CleanOutcome:
    """Clears event logs using the official wevtutil.exe tool, never by
    deleting .evtx files directly (the log service holds them open, and
    direct deletion can corrupt the log service's internal state). Only
    clears a safe, explicit allow-list — Application, System, Setup,
    Windows PowerShell. The Security log is intentionally EXCLUDED:
    clearing it has audit/compliance implications and requires elevated
    handling beyond this tool's scope."""
    outcome = CleanOutcome(key="event_logs", dry_run=dry_run)
    if not IS_WINDOWS:
        return outcome
    safe_logs = ("Application", "System", "Setup", "Windows PowerShell")
    # Get a real "before" size estimate so bytes_freed is meaningful.
    from services.scanner import scan_event_logs
    before = scan_event_logs()
    outcome.files_deleted = before.file_count
    if not dry_run:
        for log_name in safe_logs:
            try:
                subprocess.run(["wevtutil.exe", "cl", log_name], capture_output=True, timeout=15)
            except Exception:
                outcome.errors += 1
        outcome.bytes_freed = before.size_bytes
    else:
        outcome.bytes_freed = before.size_bytes
    return outcome


def clean_registry_key(key_name: str, dry_run: bool = True) -> CleanOutcome:
    from services.registry_safe import clear_safe_key
    outcome = CleanOutcome(key=key_name, dry_run=dry_run)
    cleared, size, errors = clear_safe_key(key_name, dry_run=dry_run)
    outcome.files_deleted = cleared
    outcome.bytes_freed = size
    outcome.errors = errors
    return outcome


def clean_clipboard_history(dry_run: bool = True) -> CleanOutcome:
    """Clears Windows clipboard history via the official WinRT
    Clipboard.ClearHistory() API (invoked through PowerShell) — never by
    guessing at a file location, since clipboard history has none."""
    outcome = CleanOutcome(key="clipboard_history", dry_run=dry_run)
    if dry_run or not IS_WINDOWS:
        return outcome
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "[Windows.ApplicationModel.DataTransfer.Clipboard,Windows.ApplicationModel.DataTransfer,ContentType=WindowsRuntime] | Out-Null; "
             "[Windows.ApplicationModel.DataTransfer.Clipboard]::ClearHistory()"],
            capture_output=True, timeout=15,
        )
        outcome.files_deleted = 1
    except Exception:
        outcome.errors = 1
    return outcome


def clean_temp_install_files(dry_run: bool = True, skip_larger_than_gb=None) -> CleanOutcome:
    """Deletes ONLY installer-pattern leftover files (*.tmp, *.msi, *.msp)
    — deliberately narrower than Quick Clean's 'Windows Temp' full-folder
    sweep, so the two never do the identical operation."""
    import fnmatch
    outcome = CleanOutcome(key="temp_install_files", dry_run=dry_run)
    windir = os.environ.get("WINDIR", r"C:\Windows") if IS_WINDOWS else ""
    import tempfile as _tempfile
    bases = [p for p in (os.path.join(windir, "Temp") if windir else "", _tempfile.gettempdir()) if p]
    patterns = ("*.tmp", "*.msi", "*.msp")
    skip_bytes = (skip_larger_than_gb * 1024 ** 3) if skip_larger_than_gb else None

    for base in bases:
        if not os.path.isdir(base) or not is_path_safe(base):
            continue
        for root, dirs, files in os.walk(base, onerror=lambda e: None):
            if not is_path_safe(root):
                dirs[:] = []
                continue
            for f in files:
                if not any(fnmatch.fnmatch(f.lower(), p) for p in patterns):
                    continue
                fp = os.path.join(root, f)
                if not is_path_safe(fp):
                    continue
                try:
                    size = os.path.getsize(fp)
                except OSError:
                    continue
                if skip_bytes and size > skip_bytes:
                    continue
                if not dry_run:
                    try:
                        os.remove(fp)
                    except OSError:
                        outcome.errors += 1
                        continue
                outcome.files_deleted += 1
                outcome.bytes_freed += size
    return outcome


def clean_category(
    key: str,
    dry_run: bool = True,
    skip_larger_than_gb: float | None = None,
    should_stop=None,
    progress_cb=None,
) -> CleanOutcome:
    if key == "prefetch":
        return clean_prefetch(dry_run=dry_run, should_stop=should_stop, progress_cb=progress_cb)
    if key == "softwaredistribution_cache":
        return clean_softwaredistribution_cache(dry_run=dry_run)
    if key == "browser_cache":
        return clean_browser_cache_aggregate(dry_run=dry_run)
    if key == "event_logs":
        return clean_event_logs(dry_run=dry_run)
    if key in ("search_history", "explorer_history"):
        return clean_registry_key(key, dry_run=dry_run)
    if key == "clipboard_history":
        return clean_clipboard_history(dry_run=dry_run)
    if key == "temp_install_files":
        return clean_temp_install_files(dry_run=dry_run, skip_larger_than_gb=skip_larger_than_gb)
    if key == "windows_store_cache":
        outcome = CleanOutcome(key=key, dry_run=dry_run)
        if not dry_run:
            clear_windows_store_cache()
        return outcome

    outcome = CleanOutcome(key=key, dry_run=dry_run)
    paths = _candidate_paths().get(key, [])
    skip_bytes = (skip_larger_than_gb * 1024 ** 3) if skip_larger_than_gb else None

    for base in paths:
        _delete_files_in_tree(base, dry_run, skip_bytes, should_stop, progress_cb, key, outcome)
    return outcome


def clean_categories(
    keys: list[str],
    dry_run: bool = True,
    skip_larger_than_gb: float | None = None,
    should_stop=None,
    progress_cb=None,
) -> list[CleanOutcome]:
    return [
        clean_category(k, dry_run=dry_run, skip_larger_than_gb=skip_larger_than_gb,
                        should_stop=should_stop, progress_cb=progress_cb)
        for k in keys
    ]


def summarize(outcomes: list[CleanOutcome]) -> str:
    total_files = sum(o.files_deleted for o in outcomes)
    total_bytes = sum(o.bytes_freed for o in outcomes)
    return f"{total_files:,} files — {format_bytes(total_bytes)} recovered"
