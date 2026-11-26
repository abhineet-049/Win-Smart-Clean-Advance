"""
services/scanner.py
====================
Per-category scan logic. Walks real filesystem locations and returns
(file_count, total_size_bytes) for each cleanable category so the UI shows
genuine numbers rather than placeholders wherever the category maps to an
actual folder.

SAFETY: see SAFE_PATH_BLOCKLIST / is_path_safe() below. These are enforced
independently of _candidate_paths(), as a hard floor — see
SECURITY_AUDIT.md for the incident this defends against (a prior mapping
pointed "windows_store_cache" at %LocalAppData%\\Packages, the AppX/UWP
package-data root, which corrupted Store apps and App Execution Aliases
when cleaned).

Categories that require deep Windows-only APIs (DISM component store
internals, memory dump enumeration via WER APIs, DirectX shader cache
enumeration, etc.) fall back to a clearly-labeled estimate — see
NEEDS_WINDOWS_API below — since implementing those from scratch is out of
scope per the build brief. "Windows Store Cache" cleaning is implemented
via the official wsreset.exe tool instead (see services/cleaner.py),
never by direct file deletion.
"""

from __future__ import annotations
import os
import platform
import tempfile
import fnmatch
from dataclasses import dataclass

IS_WINDOWS = platform.system() == "Windows"

NEEDS_WINDOWS_API = {
    "dism_component_store",
    "memory_dumps",
    "windows_error_reports",
}

# --------------------------------------------------------------------------
# SAFETY: hard-coded blocklist. No scan or delete operation may touch a path
# under any of these, regardless of what a category mapping says. Checked
# via realpath() so a junction/symlink cannot be used to route around it.
# --------------------------------------------------------------------------
def _safe_blocklist() -> list[str]:
    if not IS_WINDOWS:
        return []
    local = os.environ.get("LOCALAPPDATA", "")
    windir = os.environ.get("WINDIR", r"C:\Windows")
    system_drive = os.environ.get("SystemDrive", "C:")
    return [
        os.path.join(local, "Packages"),                                    # AppX/UWP per-user app data
        os.path.join(local, "Microsoft", "WindowsApps"),                    # App Execution Aliases
        os.path.join(system_drive + os.sep, "Program Files", "WindowsApps"),  # AppX package binaries
        os.path.join(system_drive + os.sep, "ProgramData", "Microsoft", "Windows", "AppRepository"),  # AppX registration DB
        os.path.join(windir, "WinSxS"),                                     # side-by-side store (DISM-only)
        os.path.join(windir, "System32"),
        os.path.join(windir, "SysWOW64"),
    ]


SAFE_PATH_BLOCKLIST = _safe_blocklist()


def is_path_safe(path: str) -> bool:
    """Returns False if `path` is under any blocklisted root. Always call
    this before scanning OR deleting anything, independent of category
    mapping — this is the defense-in-depth floor."""
    if not path:
        return False
    try:
        real = os.path.realpath(path)
    except OSError:
        return False
    for blocked in SAFE_PATH_BLOCKLIST:
        if not blocked:
            continue
        try:
            blocked_real = os.path.realpath(blocked)
        except OSError:
            continue
        if real == blocked_real or real.startswith(blocked_real + os.sep):
            return False
    return True


@dataclass
class ScanResult:
    key: str
    file_count: int = 0
    size_bytes: int = 0
    path: str = ""
    error: str = ""


def _walk_size(path: str) -> tuple[int, int]:
    """Returns (file_count, total_size_bytes) for a directory tree.
    Silently skips files/dirs it cannot access (locked, permission denied).
    Refuses to walk anything that fails is_path_safe()."""
    count = 0
    total = 0
    if not path or not os.path.isdir(path) or not is_path_safe(path):
        return 0, 0
    for root, dirs, files in os.walk(path, topdown=True, onerror=lambda e: None):
        if not is_path_safe(root):
            dirs[:] = []  # prune: do not descend into a blocklisted subtree
            continue
        for f in files:
            fp = os.path.join(root, f)
            try:
                total += os.path.getsize(fp)
                count += 1
            except OSError:
                continue
    return count, total


def _walk_glob_size(path: str, pattern: str) -> tuple[int, int]:
    """Like _walk_size but only counts files matching `pattern` (e.g. '*.pf')
    in the top-level of `path` — used for Prefetch, where only the .pf trace
    files are safe to remove, never Layout.ini or the folder itself."""
    count = 0
    total = 0
    if not path or not os.path.isdir(path) or not is_path_safe(path):
        return 0, 0
    try:
        for name in os.listdir(path):
            if not fnmatch.fnmatch(name.lower(), pattern.lower()):
                continue
            fp = os.path.join(path, name)
            if os.path.isfile(fp):
                try:
                    total += os.path.getsize(fp)
                    count += 1
                except OSError:
                    continue
    except OSError:
        pass
    return count, total


def _candidate_paths() -> dict[str, list[str]]:
    """Maps category key -> list of real candidate folders on this OS.
    NOTE: prefetch is intentionally NOT walked by the generic mechanism —
    see scan_prefetch()/clean_prefetch() which only ever touch *.pf files.
    "windows_store_cache" is intentionally absent — see clear_windows_store_cache()."""
    if IS_WINDOWS:
        local = os.environ.get("LOCALAPPDATA", "")
        roaming = os.environ.get("APPDATA", "")
        userprofile = os.environ.get("USERPROFILE", os.path.expanduser("~"))
        windir = os.environ.get("WINDIR", r"C:\Windows")
        return {
            "windows_temp": [os.path.join(windir, "Temp")],
            "user_temp": [tempfile.gettempdir()],
            "recycle_bin": [r"C:\$Recycle.Bin"],
            "thumbnail_cache": [os.path.join(local, "Microsoft", "Windows", "Explorer")],
            "windows_update_cleanup": [os.path.join(windir, "SoftwareDistribution", "Download")],
            "softwaredistribution_cache": [os.path.join(windir, "SoftwareDistribution")],
            "delivery_optimization": [os.path.join(windir, "SoftwareDistribution", "DeliveryOptimization")],
            "internet_temp": [os.path.join(local, "Microsoft", "Windows", "INetCache")],
            "recent_files": [os.path.join(userprofile, "AppData", "Roaming", "Microsoft", "Windows", "Recent")],
            "error_reports": [os.path.join(local, "Microsoft", "Windows", "WER")],
            "directx_shader_cache": [os.path.join(local, "D3DSCache")],
            "memory_dumps": [os.path.join(windir, "Minidump")],
            "upgrade_logs": [os.path.join(windir, "Panther")],
            "recent_documents": [os.path.join(roaming, "Microsoft", "Windows", "Recent")],
            "activity_history": [os.path.join(local, "ConnectedDevicesPlatform")],
        }
    # Non-Windows dev fallback so the same scan code path can be exercised.
    tmp = tempfile.gettempdir()
    home = os.path.expanduser("~")
    return {
        "windows_temp": [tmp],
        "user_temp": [tmp],
        "recycle_bin": [os.path.join(home, ".local", "share", "Trash")],
        "thumbnail_cache": [os.path.join(home, ".cache", "thumbnails")],
        "windows_update_cleanup": [],
        "softwaredistribution_cache": [],
        "delivery_optimization": [],
        "internet_temp": [os.path.join(home, ".cache")],
        "recent_files": [],
        "error_reports": [],
        "directx_shader_cache": [],
        "memory_dumps": [],
        "upgrade_logs": [],
        "recent_documents": [],
        "activity_history": [],
    }


def scan_event_logs() -> ScanResult:
    """Reports the real on-disk size of the safe-to-clear event logs
    (Application, System, Windows PowerShell, Setup) — NOT Security, which
    is intentionally excluded (see clean_event_logs in cleaner.py)."""
    windir = os.environ.get("WINDIR", r"C:\Windows") if IS_WINDOWS else ""
    logs_dir = os.path.join(windir, "System32", "winevt", "Logs") if windir else ""
    safe_names = ("Application.evtx", "System.evtx", "Setup.evtx",
                  "Windows PowerShell.evtx")
    if not logs_dir or not os.path.isdir(logs_dir):
        return ScanResult(key="event_logs", error="Requires Windows — using estimate")
    count, size = 0, 0
    for name in safe_names:
        fp = os.path.join(logs_dir, name)
        if os.path.isfile(fp) and is_path_safe(fp):
            try:
                size += os.path.getsize(fp)
                count += 1
            except OSError:
                continue
    return ScanResult(key="event_logs", file_count=count, size_bytes=size, path=logs_dir)


def scan_registry_key(key_name: str) -> ScanResult:
    from services.registry_safe import scan_safe_key
    count, size = scan_safe_key(key_name)
    return ScanResult(key=key_name, file_count=count, size_bytes=size)


def scan_clipboard_history() -> ScanResult:
    """Clipboard history has no meaningful file/byte size to report (it's
    in-memory + a WinRT-managed store) — this is an action-only category,
    shown with '—' counts in the UI."""
    return ScanResult(key="clipboard_history", error="Action-only — no size preview available")


def scan_temp_install_files() -> ScanResult:
    """Scans ONLY installer-pattern leftover files (*.tmp, *.msi, *.msp)
    inside the temp folders — deliberately narrower than Quick Clean's
    'Windows Temp' (which clears everything in those folders). This keeps
    Maintenance's 'Temporary Installation Files' meaningfully distinct
    rather than a duplicate of Quick Clean's full-folder sweep."""
    windir = os.environ.get("WINDIR", r"C:\Windows") if IS_WINDOWS else ""
    bases = [p for p in (os.path.join(windir, "Temp") if windir else "", tempfile.gettempdir()) if p]
    patterns = ("*.tmp", "*.msi", "*.msp")
    count, size = 0, 0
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
                try:
                    size += os.path.getsize(fp)
                    count += 1
                except OSError:
                    continue
    return ScanResult(key="temp_install_files", file_count=count, size_bytes=size)


def scan_category(key: str) -> ScanResult:
    if key == "prefetch":
        return scan_prefetch()
    if key == "browser_cache":
        return scan_browser_cache_aggregate()
    if key == "event_logs":
        return scan_event_logs()
    if key in ("search_history", "explorer_history"):
        return scan_registry_key(key)
    if key == "clipboard_history":
        return scan_clipboard_history()
    if key == "temp_install_files":
        return scan_temp_install_files()
    paths = _candidate_paths().get(key, [])
    if not paths:
        return ScanResult(key=key, error="Requires Windows API — using estimate")
    count, size = 0, 0
    used_path = ""
    for p in paths:
        if os.path.isdir(p) and is_path_safe(p):
            c, s = _walk_size(p)
            count += c
            size += s
            used_path = p
    return ScanResult(key=key, file_count=count, size_bytes=size, path=used_path)


def scan_browser_cache_aggregate() -> ScanResult:
    """Aggregates the 'cache' cleaning item across every auto-detected
    installed browser (services.browser_detect) — used by Quick Clean's
    single 'Browser Cache' row so Quick Clean doesn't need its own
    per-browser breakdown (that lives on the dedicated Browsers page)."""
    from services import browser_detect as bd
    total_count, total_size = 0, 0
    for browser in bd.detect_installed_browsers():
        c, s = bd.scan_browser_item(browser, "cache")
        total_count += c
        total_size += s
    return ScanResult(key="browser_cache", file_count=total_count, size_bytes=total_size)


def scan_prefetch() -> ScanResult:
    """Prefetch is special-cased: only *.pf trace files are ever counted or
    removed. Layout.ini, ReadyBoot data, and the Prefetch folder itself are
    never touched — see SECURITY_AUDIT.md finding #4."""
    windir = os.environ.get("WINDIR", r"C:\Windows") if IS_WINDOWS else ""
    path = os.path.join(windir, "Prefetch") if windir else ""
    if not path or not os.path.isdir(path):
        return ScanResult(key="prefetch", error="Requires Windows — using estimate")
    count, size = _walk_glob_size(path, "*.pf")
    return ScanResult(key="prefetch", file_count=count, size_bytes=size, path=path)


def scan_categories(keys: list[str], progress_cb=None) -> dict[str, ScanResult]:
    """Scans a list of categories, optionally reporting progress via
    progress_cb(done, total, key)."""
    results = {}
    total = len(keys)
    for i, key in enumerate(keys, start=1):
        results[key] = scan_category(key)
        if progress_cb:
            progress_cb(i, total, key)
    return results


def format_bytes(num_bytes: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if num_bytes < 1024.0:
            return f"{num_bytes:.2f} {unit}" if unit != "B" else f"{int(num_bytes)} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.2f} PB"
