"""
app_config.py
=============
Single source of truth for every piece of branding, versioning and path
information used across the application.

Every window, dialog, report, log entry, export, version-info resource and
piece of "About" text MUST read from this module instead of hard-coding
strings. To rebrand the product, or bump the version, edit ONLY this file.
"""

from __future__ import annotations
import os
from dataclasses import dataclass, field


# --------------------------------------------------------------------------
# Identity / Branding
# --------------------------------------------------------------------------
TOOL_NAME: str = "Win Smart Clean Advance"
PRODUCT_NAME: str = "Win Smart Clean Advance"
EDITION: str = "Advance Edition"
VERSION: str = "1.0.0"
VERSION_DISPLAY: str = "V1.0"
BUILD_NUMBER: str = "1.0.0.0"
RELEASE_DATE: str = "01 Jan 2026"

COMPANY: str = "ABC_Comp"
PUBLISHER: str = "ABC_Comp"
DEVELOPER: str = "ABC_Engineer"
DEVELOPER_TITLE: str = "Software Developer & Vision Architect"

BRANDING: str = f"{TOOL_NAME} {VERSION_DISPLAY}"
WINDOW_TITLE: str = f"{TOOL_NAME} {VERSION_DISPLAY} — {EDITION}"

WEBSITE: str = "https://www.abccomp.example.com"
SUPPORT_EMAIL: str = "support@abccomp.example.com"

COPYRIGHT: str = f"© 2026 {COMPANY}. All Rights Reserved."
LICENSE: str = "Licensed under the ABC_Comp End-User License Agreement (EULA)."

APPLICATION_GUID: str = "8f2a1c4e-6b3d-4a9f-9e7c-2d5f1a0b3c6e"
EXECUTABLE_NAME: str = "WinSmartCleanAdvance.exe"
ICON_PATH: str = os.path.join("resources", "icons", "app.ico")

# --------------------------------------------------------------------------
# UI defaults
# --------------------------------------------------------------------------
THEME: str = "Dark (Blue)"
LANGUAGE: str = "English"

# --------------------------------------------------------------------------
# Filesystem locations
# --------------------------------------------------------------------------
APP_DATA_ROOT: str = os.path.join(os.path.expanduser("~"), ".win_smart_clean")
LOG_FOLDER: str = os.path.join(APP_DATA_ROOT, "Logs")
REPORTS_FOLDER: str = os.path.join(APP_DATA_ROOT, "Reports")
DATABASE_PATH: str = os.path.join(APP_DATA_ROOT, "winsmartclean.db")

for _p in (APP_DATA_ROOT, LOG_FOLDER, REPORTS_FOLDER):
    try:
        os.makedirs(_p, exist_ok=True)
    except OSError:
        pass

# --------------------------------------------------------------------------
# Security defaults
# --------------------------------------------------------------------------
# Preconfigured password used the first time the app runs (before the user
# sets their own via Settings > Change Password). Change this here to
# change the out-of-the-box default everywhere it's referenced.
DEFAULT_PASSWORD: str = "1111"

# --------------------------------------------------------------------------
# Marketing / About copy
# --------------------------------------------------------------------------
SLOGAN: str = "Clean Smarter. Run Faster."

PRODUCT_DESCRIPTION: str = (
    "Professional Windows cleaning & maintenance suite for junk removal, "
    "privacy protection, browser cleanup and system optimization."
)

ABOUT_TITLE: str = f"{TOOL_NAME} {VERSION_DISPLAY}"

ABOUT_TOOL_USE_SHORT: str = (
    "A professional Windows cleaning and maintenance suite."
)

ABOUT_DEVELOPED_BY: str = f"Developed & Published by: {COMPANY}"
ABOUT_DEVELOPER_LINE: str = f"Software Developer & Vision Architect: {DEVELOPER}"

ABOUT_DESCRIPTION: str = (
    "Built with enterprise-grade architecture to deliver reliable, secure "
    "and high-performance system cleaning, privacy protection and "
    "maintenance tools for modern Windows PCs."
)


@dataclass(frozen=True)
class AppConfig:
    """Convenience read-only bundle, in case code prefers an object over
    module-level constants (e.g. when passing config through a constructor)."""

    tool_name: str = TOOL_NAME
    product_name: str = PRODUCT_NAME
    edition: str = EDITION
    version: str = VERSION
    version_display: str = VERSION_DISPLAY
    build_number: str = BUILD_NUMBER
    release_date: str = RELEASE_DATE
    company: str = COMPANY
    publisher: str = PUBLISHER
    developer: str = DEVELOPER
    developer_title: str = DEVELOPER_TITLE
    branding: str = BRANDING
    window_title: str = WINDOW_TITLE
    website: str = WEBSITE
    support_email: str = SUPPORT_EMAIL
    copyright: str = COPYRIGHT
    license: str = LICENSE
    application_guid: str = APPLICATION_GUID
    executable_name: str = EXECUTABLE_NAME
    icon_path: str = ICON_PATH
    theme: str = THEME
    language: str = LANGUAGE
    log_folder: str = LOG_FOLDER
    reports_folder: str = REPORTS_FOLDER
    about_title: str = ABOUT_TITLE
    about_description: str = ABOUT_DESCRIPTION
    product_description: str = PRODUCT_DESCRIPTION
    slogan: str = SLOGAN


CONFIG = AppConfig()
