"""
ui/theme.py
===========
Design tokens for the "cyber-tech" dark cyan theme. Custom-painted widgets
(donut gauges, toggle switches, risk badges) read colors from here so the
whole app can be re-themed by editing a single module, the same way branding
is centralized in app_config.py.
"""

BG_ROOT = "#0a0d14"
BG_PANEL = "#0e1420"
BG_PANEL_ALT = "#101826"
BG_CARD = "#0c111c"
BG_INPUT = "#0b1119"

BORDER = "#173042"
BORDER_BRIGHT = "#1f4a5e"

ACCENT = "#22d3ee"
ACCENT_BRIGHT = "#5eead4"
ACCENT_DIM = "#0e7490"

TEXT_PRIMARY = "#e7f6fb"
TEXT_SECONDARY = "#7b93a3"
TEXT_MUTED = "#4d6373"

STATUS_LOW = "#22d3ee"      # cyan - low risk / safe
STATUS_MEDIUM = "#f59e0b"   # amber - medium risk
STATUS_HIGH = "#ef4444"     # red - high risk / error
STATUS_SUCCESS = "#22c55e"  # green - success / recoverable

SIDEBAR_WIDTH = 240
RIGHT_PANEL_WIDTH = 330
TOPBAR_HEIGHT = 92
STATUSBAR_HEIGHT = 48
RADIUS = 6

FONT_FAMILY = "Segoe UI, Arial, sans-serif"

DONUT_COLORS = [ACCENT, "#7c3aed", STATUS_SUCCESS, STATUS_MEDIUM, "#ec4899", "#3b82f6"]


def risk_color(level: str) -> str:
    level = (level or "").upper()
    if level == "HIGH":
        return STATUS_HIGH
    if level == "MEDIUM":
        return STATUS_MEDIUM
    return STATUS_LOW
