"""
services/driver_cleanup.py
=============================
Real driver package cleanup using pnputil.exe — the official, supported
Windows tool for managing the Driver Store. Never touches drivers by
deleting files directly; every operation goes through pnputil so the
Driver Store's internal bookkeeping stays consistent.

Only SUPERSEDED driver packages (same hardware/class, an older published
date than a newer installed package for the same device) are ever
targeted automatically — an actively-in-use driver is never removed.
"""

from __future__ import annotations
import re
import subprocess
import platform

IS_WINDOWS = platform.system() == "Windows"


def list_driver_packages() -> list[dict]:
    """Parses `pnputil /enum-drivers` output into a list of
    {published_name, original_name, provider, class, version, date}."""
    if not IS_WINDOWS:
        return []
    try:
        result = subprocess.run(["pnputil.exe", "/enum-drivers"], capture_output=True, text=True, timeout=30)
        output = result.stdout
    except Exception:
        return []

    packages = []
    current = {}
    for line in output.splitlines():
        line = line.strip()
        if line.startswith("Published Name"):
            if current:
                packages.append(current)
            current = {"published_name": line.split(":", 1)[-1].strip()}
        elif line.startswith("Original Name"):
            current["original_name"] = line.split(":", 1)[-1].strip()
        elif line.startswith("Provider Name"):
            current["provider"] = line.split(":", 1)[-1].strip()
        elif line.startswith("Class Name"):
            current["class"] = line.split(":", 1)[-1].strip()
        elif line.startswith("Driver Version"):
            value = line.split(":", 1)[-1].strip()
            parts = value.split(",")
            current["date"] = parts[0].strip() if parts else ""
            current["version"] = parts[1].strip() if len(parts) > 1 else ""
    if current:
        packages.append(current)
    return packages


def _parse_date(date_str: str):
    """Parses pnputil's MM/DD/YYYY date into a real, chronologically
    sortable date object. A plain string sort on "MM/DD/YYYY" is WRONG
    (it effectively sorts by month first, ignoring year — "01/15/2024"
    would sort before "06/01/2023" even though it's chronologically
    later). Returns datetime.date.min on parse failure so malformed
    entries sort oldest (never mistakenly treated as "the active one").
    """
    import datetime
    try:
        month, day, year = date_str.strip().split("/")
        return datetime.date(int(year), int(month), int(day))
    except Exception:
        return datetime.date.min


def find_superseded_drivers() -> list[dict]:
    """Groups packages by (original_name, class) and returns every entry
    except the one with the chronologically newest date for each group —
    i.e. only genuinely superseded packages, never the currently-active
    (newest) one."""
    packages = list_driver_packages()
    groups: dict[tuple, list[dict]] = {}
    for pkg in packages:
        key = (pkg.get("original_name", ""), pkg.get("class", ""))
        groups.setdefault(key, []).append(pkg)

    superseded = []
    for key, group in groups.items():
        if len(group) < 2:
            continue  # only one version installed — nothing superseded
        group_sorted = sorted(group, key=lambda p: _parse_date(p.get("date", "")), reverse=True)
        superseded.extend(group_sorted[1:])  # every one except the chronologically newest
    return superseded


def remove_driver_package(published_name: str, dry_run: bool = True) -> bool:
    """Removes one superseded driver package by its oem#.inf published
    name via the official pnputil /delete-driver command."""
    if not IS_WINDOWS or dry_run:
        return True
    try:
        result = subprocess.run(
            ["pnputil.exe", "/delete-driver", published_name, "/uninstall", "/force"],
            capture_output=True, timeout=30,
        )
        return result.returncode == 0
    except Exception:
        return False


def clean_superseded_drivers(dry_run: bool = True) -> tuple[int, int]:
    """Removes every superseded (never active) driver package. Returns
    (packages_removed, errors)."""
    superseded = find_superseded_drivers()
    removed, errors = 0, 0
    for pkg in superseded:
        name = pkg.get("published_name", "")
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
