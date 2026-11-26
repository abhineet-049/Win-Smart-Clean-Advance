"""
services/registry_safe.py
============================
Extremely narrow, explicitly allow-listed registry operations — the
opposite design from services.scanner's blocklist (deny-by-default vs
allow-by-default), used here because registry edits are higher-risk than
file deletion and deserve the stricter posture.

ONLY these two keys are ever touched, and only their VALUES are cleared
(the keys themselves are never deleted):

  - HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\WordWheelQuery
    (Windows Explorer / search box search-term history)
  - HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\TypedPaths
    (Windows Explorer address-bar typed-path history)

No other registry path is reachable through this module. This is a direct
response to SECURITY_AUDIT.md — registry cleaning in this project is
intentionally kept to a hand-vetted allow-list rather than a general
"registry cleaner" that walks HKCR/HKCU\\Software\\Classes/AppX.
"""

from __future__ import annotations
import platform

IS_WINDOWS = platform.system() == "Windows"

SAFE_KEYS = {
    "search_history": r"Software\Microsoft\Windows\CurrentVersion\Explorer\WordWheelQuery",
    "explorer_history": r"Software\Microsoft\Windows\CurrentVersion\Explorer\TypedPaths",
}


def _count_values(subkey: str) -> tuple[int, int]:
    """Returns (value_count, approx_size_bytes) for a HKCU subkey. Size is
    approximate (sum of raw value data lengths) since registry values don't
    have a real "file size" — shown to the user as an estimate."""
    if not IS_WINDOWS:
        return 0, 0
    try:
        import winreg
    except ImportError:
        return 0, 0
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey) as key:
            count = 0
            size = 0
            i = 0
            while True:
                try:
                    name, data, _type = winreg.EnumValue(key, i)
                except OSError:
                    break
                count += 1
                try:
                    size += len(str(data).encode("utf-8", errors="ignore"))
                except Exception:
                    size += 32
                i += 1
            return count, size
    except FileNotFoundError:
        return 0, 0
    except OSError:
        return 0, 0


def scan_safe_key(key_name: str) -> tuple[int, int]:
    subkey = SAFE_KEYS.get(key_name)
    if not subkey:
        return 0, 0
    return _count_values(subkey)


def clear_safe_key(key_name: str, dry_run: bool = True) -> tuple[int, int, int]:
    """Clears all VALUES under an allow-listed key (never deletes the key
    itself). Returns (values_cleared, approx_bytes, errors)."""
    subkey = SAFE_KEYS.get(key_name)
    if not subkey or not IS_WINDOWS:
        return 0, 0, 0
    try:
        import winreg
    except ImportError:
        return 0, 0, 0

    count, size = _count_values(subkey)
    if dry_run or count == 0:
        return count, size, 0

    errors = 0
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey, 0, winreg.KEY_ALL_ACCESS) as key:
            # collect names first — can't enumerate and delete in the same pass
            names = []
            i = 0
            while True:
                try:
                    name, _data, _type = winreg.EnumValue(key, i)
                    names.append(name)
                    i += 1
                except OSError:
                    break
            for name in names:
                try:
                    winreg.DeleteValue(key, name)
                except OSError:
                    errors += 1
    except OSError:
        return 0, 0, 1

    return count - errors, size, errors
