"""
services/browser_detect.py
=============================
Real browser auto-detection + per-browser, per-item real file scanning.

Detection is by profile-folder existence (no registry/COM dependency
needed) — if a browser's user-data folder exists, it's installed and gets
a card; if not, it's hidden entirely, per the build brief.

Each browser exposes the same set of cleaning items. Chromium-family
browsers (Edge, Chrome, Brave, Opera, Opera GX, Vivaldi, Chromium, Edge
WebView2) share one profile layout; Firefox uses its own.

Real sizes are computed directly from the actual files/folders Chromium
and Firefox use on disk — no SQLite parsing needed, since Cookies/History/
Web Data/Login Data are each their own physical file that the browser
recreates automatically on next launch.
"""

from __future__ import annotations
import os
import platform
import glob

IS_WINDOWS = platform.system() == "Windows"


def _local():
    return os.environ.get("LOCALAPPDATA", "") if IS_WINDOWS else os.path.expanduser("~/.cache")


def _roaming():
    return os.environ.get("APPDATA", "") if IS_WINDOWS else os.path.expanduser("~/.config")


# Chromium-family browsers: (key, display name, profile root relative to LOCALAPPDATA, default profile subfolder)
_CHROMIUM_BROWSERS = [
    ("edge", "Microsoft Edge", os.path.join("Microsoft", "Edge", "User Data")),
    ("chrome", "Google Chrome", os.path.join("Google", "Chrome", "User Data")),
    ("brave", "Brave", os.path.join("BraveSoftware", "Brave-Browser", "User Data")),
    ("opera", "Opera", os.path.join("Opera Software", "Opera Stable")),
    ("opera_gx", "Opera GX", os.path.join("Opera Software", "Opera GX Stable")),
    ("vivaldi", "Vivaldi", os.path.join("Vivaldi", "User Data")),
    ("chromium", "Chromium", os.path.join("Chromium", "User Data")),
    ("edge_webview2", "Microsoft Edge WebView2", os.path.join("Microsoft", "EdgeWebView", "User Data")),
]


def detect_installed_browsers() -> list[dict]:
    """Returns only browsers that are actually installed (profile folder exists)."""
    local = _local()
    roaming = _roaming()
    found = []

    for key, name, rel_root in _CHROMIUM_BROWSERS:
        root = os.path.join(local, rel_root)
        # Opera/Opera GX don't use a "User Data\Default" split like Chrome does
        profile = root if key in ("opera", "opera_gx") else os.path.join(root, "Default")
        if os.path.isdir(root):
            found.append({"key": key, "name": name, "family": "chromium", "root": root, "profile": profile})

    firefox_root = os.path.join(roaming, "Mozilla", "Firefox", "Profiles") if IS_WINDOWS else \
        os.path.join(os.path.expanduser("~"), ".mozilla", "firefox")
    if os.path.isdir(firefox_root):
        profiles = [p for p in glob.glob(os.path.join(firefox_root, "*")) if os.path.isdir(p)]
        default_profile = profiles[0] if profiles else firefox_root
        found.append({"key": "firefox", "name": "Mozilla Firefox", "family": "firefox",
                       "root": firefox_root, "profile": default_profile})

    return found


def _dir_size(path: str) -> tuple[int, int]:
    count, total = 0, 0
    if not path or not os.path.isdir(path):
        return 0, 0
    for root, _dirs, files in os.walk(path, onerror=lambda e: None):
        for f in files:
            fp = os.path.join(root, f)
            try:
                total += os.path.getsize(fp)
                count += 1
            except OSError:
                continue
    return count, total


def _file_size(path: str) -> tuple[int, int]:
    if path and os.path.isfile(path):
        try:
            return 1, os.path.getsize(path)
        except OSError:
            return 0, 0
    return 0, 0


# Cleaning item definitions per family: (item_key, display name, description, resolver)
# resolver(profile_path) -> (file_count, size_bytes, [real filesystem targets])
def _chromium_items(profile: str) -> dict:
    return {
        "cache": {"name": "Internet Cache", "desc": "Temporary internet files and web cache",
                  "targets": [os.path.join(profile, "Cache"), os.path.join(profile, "Code Cache"),
                              os.path.join(profile, "GPUCache")]},
        "cookies": {"name": "Cookies", "desc": "Stored cookies and site data",
                    "targets": [os.path.join(profile, "Cookies")]},
        "history": {"name": "Browsing History", "desc": "Browsing history",
                    "targets": [os.path.join(profile, "History")]},
        "downloads": {"name": "Download History", "desc": "Downloaded files list (not the files themselves)",
                      "targets": []},  # part of History file in Chromium; nothing separate to delete safely
        "sessions": {"name": "Session Files", "desc": "Session and tab restore data",
                     "targets": [os.path.join(profile, "Sessions"), os.path.join(profile, "Session Storage")]},
        "formdata": {"name": "Saved Form Data", "desc": "Auto-fill saved form information",
                     "targets": [os.path.join(profile, "Web Data")]},
        "passwords": {"name": "Saved Passwords", "desc": "Saved login credentials (opt-in only)",
                      "targets": [os.path.join(profile, "Login Data")]},
        "permissions": {"name": "Site Permissions", "desc": "Per-site permission settings",
                        "targets": [os.path.join(profile, "Preferences")]},
        "storage": {"name": "IndexedDB / Local Storage", "desc": "Site-stored local data",
                    "targets": [os.path.join(profile, "IndexedDB"), os.path.join(profile, "Local Storage")]},
        "service_worker": {"name": "Service Worker Cache", "desc": "Cached service worker data",
                           "targets": [os.path.join(profile, "Service Worker")]},
    }


def _firefox_items(profile: str) -> dict:
    return {
        "cache": {"name": "Internet Cache", "desc": "Temporary internet files and web cache",
                  "targets": [os.path.join(profile, "cache2")]},
        "cookies": {"name": "Cookies", "desc": "Stored cookies and site data",
                    "targets": [os.path.join(profile, "cookies.sqlite")]},
        "history": {"name": "Browsing History", "desc": "Browsing history",
                    "targets": [os.path.join(profile, "places.sqlite")]},
        "downloads": {"name": "Download History", "desc": "Downloaded files list",
                      "targets": []},  # part of places.sqlite in Firefox too
        "sessions": {"name": "Session Files", "desc": "Session restore data",
                     "targets": [os.path.join(profile, "sessionstore.jsonlz4"),
                                 os.path.join(profile, "sessionstore-backups")]},
        "formdata": {"name": "Saved Form Data", "desc": "Auto-fill saved form information",
                     "targets": [os.path.join(profile, "formhistory.sqlite")]},
        "passwords": {"name": "Saved Passwords", "desc": "Saved login credentials (opt-in only)",
                      "targets": [os.path.join(profile, "logins.json"), os.path.join(profile, "key4.db")]},
        "permissions": {"name": "Site Permissions", "desc": "Per-site permission settings",
                        "targets": [os.path.join(profile, "permissions.sqlite")]},
        "storage": {"name": "IndexedDB / Local Storage", "desc": "Site-stored local data",
                    "targets": [os.path.join(profile, "storage")]},
        "service_worker": {"name": "Service Worker Cache", "desc": "Cached service worker data",
                           "targets": [os.path.join(profile, "storage", "default")]},
    }


def get_browser_items(browser: dict) -> dict:
    return _chromium_items(browser["profile"]) if browser["family"] == "chromium" else _firefox_items(browser["profile"])


def scan_browser_item(browser: dict, item_key: str) -> tuple[int, int]:
    """Returns (file_count, size_bytes) for one cleaning item of one browser,
    scanning real files/folders on disk."""
    items = get_browser_items(browser)
    item = items.get(item_key)
    if not item:
        return 0, 0
    count, total = 0, 0
    for target in item["targets"]:
        if os.path.isdir(target):
            c, s = _dir_size(target)
        else:
            c, s = _file_size(target)
        count += c
        total += s
    return count, total


def clean_browser_item(browser: dict, item_key: str, dry_run: bool = True) -> tuple[int, int, int]:
    """Deletes the real targets for one browser cleaning item.
    Returns (files_deleted, bytes_freed, errors). Folder targets (Cache,
    IndexedDB, etc.) have their contents removed; single-file targets
    (Cookies, History, Web Data, Login Data) are removed outright — all of
    these are recreated automatically by the browser on next launch."""
    from services.scanner import is_path_safe

    items = get_browser_items(browser)
    item = items.get(item_key)
    if not item:
        return 0, 0, 0

    files_deleted = 0
    bytes_freed = 0
    errors = 0

    for target in item["targets"]:
        if not is_path_safe(target):
            continue
        if os.path.isdir(target):
            for root, _dirs, files in os.walk(target, topdown=False, onerror=lambda e: None):
                if not is_path_safe(root):
                    continue
                for f in files:
                    fp = os.path.join(root, f)
                    try:
                        size = os.path.getsize(fp)
                    except OSError:
                        continue
                    if not dry_run:
                        try:
                            os.remove(fp)
                        except OSError:
                            errors += 1
                            continue
                    files_deleted += 1
                    bytes_freed += size
        elif os.path.isfile(target):
            try:
                size = os.path.getsize(target)
            except OSError:
                continue
            if not dry_run:
                try:
                    os.remove(target)
                except OSError:
                    errors += 1
                    continue
            files_deleted += 1
            bytes_freed += size

    return files_deleted, bytes_freed, errors
