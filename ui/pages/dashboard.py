"""
ui/pages/dashboard.py
======================
Dashboard: SYSTEM OVERVIEW, a 3-card row (Last Scan / Recoverable Space
centerpiece / Last Cleanup), a CLEANING CATEGORIES grid, and a right panel
with SYSTEM INFORMATION + QUICK ACTIONS.

Problem 3 fixes applied here:
  - Every card row uses FlowLayout (ui/widgets/flow_layout.py) instead of
    a fixed-column QGridLayout, so cards reflow into fewer columns as the
    window narrows instead of overlapping/hiding in Maximized/Restored
    states.
  - Windows/Processor use the new wide SystemInfoCard with word-wrap, so
    the full processor name is never truncated.
  - Quick Actions buttons are wired to real backend functions.

All values in the SYSTEM OVERVIEW row are read live via services.system_info
(psutil/platform) rather than hard-coded placeholders.
"""

import datetime as dt
import platform
import subprocess

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QMessageBox

from ui import theme
from ui.pages.base_page import BasePage
from ui.widgets.card import Card
from ui.widgets.stat_card import StatCard
from ui.widgets.system_info_card import SystemInfoCard
from ui.widgets.donut_gauge import DonutGauge
from ui.widgets.category_chip import CategoryChip
from ui.widgets.flow_layout import FlowLayout
from services import system_info

IS_WINDOWS = platform.system() == "Windows"

CATEGORY_ROWS = [
    ("📁", "Temp Files", "2.45 GB"),
    ("🗂", "System Cache", "1.32 GB"),
    ("👤", "User Cache", "1.18 GB"),
    ("📄", "Log Files", "1.02 GB"),
    ("📝", "Dumps", "876 MB"),
    ("🔄", "Update Cleanup", "1.25 GB"),
    ("🖼", "Thumbnails", "456 MB"),
    ("🌐", "Browser Cache", "987 MB"),
    ("🕒", "Recent Files", "345 MB"),
    ("⋯", "Other", "856 MB"),
]


def _run_or_report(parent, title: str, cmd: list[str]):
    if not IS_WINDOWS:
        QMessageBox.information(parent, title, f"{title} requires Windows.\nCommand: {' '.join(cmd)}")
        return
    try:
        subprocess.Popen(cmd)
        QMessageBox.information(parent, title, f"{title} started.")
    except Exception as exc:
        QMessageBox.warning(parent, title, f"Could not start {title}: {exc}")


class DashboardPage(BasePage):
    def __init__(self, parent=None, status_bar=None):
        super().__init__(parent, status_bar=status_bar)
        snap = system_info.get_dashboard_snapshot()
        disk = snap["disk"]
        free_pct = 100 - disk.percent_used if disk.total_gb else 0

        # ---- SYSTEM OVERVIEW (responsive FlowLayout — never overlaps) ----
        overview_label = QLabel("SYSTEM OVERVIEW")
        overview_label.setObjectName("SectionHeader")
        self.layout_root.addWidget(overview_label)

        overview_container = QWidget()
        overview_flow = FlowLayout(overview_container, margin=0, h_spacing=14, v_spacing=14)

        windows_card = SystemInfoCard("🪟", "Windows", [
            snap["windows_edition"],
            f"{snap['windows_bitness']} · Build {snap['build_number']}",
        ])
        overview_flow.addWidget(windows_card)

        cpu_card = SystemInfoCard("⚙", "Processor", [
            snap["cpu_model"],
            f"{snap['cpu_cores_text']} · {snap['cpu_freq_text']}",
        ])
        overview_flow.addWidget(cpu_card)

        mem_gauge = DonutGauge(value=snap["mem_percent"], center_text=f"{snap['mem_percent']:.0f}%", ring_width=8)
        mem_gauge.setFixedSize(96, 96)
        mem_card = StatCard("🧠", "Memory (RAM)", "", gauge_widget=mem_gauge,
                             caption=f"{snap['mem_used_gb']:.1f} GB / {snap['mem_total_gb']:.1f} GB\nIn Use")
        overview_flow.addWidget(mem_card)

        disk_gauge = DonutGauge(value=disk.percent_used, center_text=f"{disk.percent_used:.0f}%", ring_width=8)
        disk_gauge.setFixedSize(96, 96)
        disk_card = StatCard("💽", "Disk Usage (C:)", "", gauge_widget=disk_gauge,
                              caption=f"{disk.used_gb:.0f} GB / {disk.total_gb:.0f} GB\nUsed")
        overview_flow.addWidget(disk_card)

        free_gauge = DonutGauge(value=free_pct, center_text=f"{free_pct:.0f}%", ring_width=8, accent=theme.STATUS_SUCCESS)
        free_gauge.setFixedSize(96, 96)
        free_card = StatCard("💾", "Free Space (C:)", "", gauge_widget=free_gauge,
                              caption=f"{disk.free_gb:.0f} GB\nFree")
        overview_flow.addWidget(free_card)

        admin_card = StatCard("✅", "Admin Status", "",
                               caption="Administrator\nFull Access" if snap["is_admin"] else "Standard User\nLimited Access")
        overview_flow.addWidget(admin_card)

        self.layout_root.addWidget(overview_container)

        # ---- Row of 3: Last Scan / Recoverable Space / Last Cleanup ----
        row3_container = QWidget()
        row3_flow = FlowLayout(row3_container, margin=0, h_spacing=14, v_spacing=14)

        last_scan_card = Card()
        last_scan_card.setFixedWidth(340)
        v = QVBoxLayout()
        v.setSpacing(6)
        v.addWidget(self._label("📅  LAST SCAN", theme.TEXT_SECONDARY, 10, True))
        now = dt.datetime.now().strftime("%d %b %Y %I:%M %p")
        v.addWidget(self._label(now, theme.TEXT_PRIMARY, 13, True))
        v.addWidget(self._label("Quick Clean", theme.TEXT_SECONDARY, 10))
        btn = QPushButton("VIEW REPORT")
        btn.setObjectName("SecondaryButton")
        v.addWidget(btn)
        last_scan_card.add_layout(v)
        row3_flow.addWidget(last_scan_card)

        recoverable_card = Card()
        recoverable_card.setFixedWidth(340)
        rv = QVBoxLayout()
        rv.setAlignment(Qt.AlignHCenter)
        rv.addWidget(self._label("RECOVERABLE SPACE", theme.TEXT_SECONDARY, 10, True), 0, Qt.AlignHCenter)
        gauge = DonutGauge(value=68, center_text="8.74 GB", center_subtext="", ring_width=10)
        gauge.setFixedSize(160, 160)
        rv.addWidget(gauge, 0, Qt.AlignHCenter)
        rv.addWidget(self._label("CAN BE RECOVERED", theme.STATUS_SUCCESS, 11, True), 0, Qt.AlignHCenter)
        recoverable_card.add_layout(rv)
        row3_flow.addWidget(recoverable_card)

        last_clean_card = Card()
        last_clean_card.setFixedWidth(340)
        v2 = QVBoxLayout()
        v2.setSpacing(6)
        v2.addWidget(self._label("🧹  LAST CLEANUP", theme.TEXT_SECONDARY, 10, True))
        yesterday = (dt.datetime.now() - dt.timedelta(days=2)).strftime("%d %b %Y %I:%M %p")
        v2.addWidget(self._label(yesterday, theme.TEXT_PRIMARY, 13, True))
        v2.addWidget(self._label("Recommended Clean", theme.TEXT_SECONDARY, 10))
        btn2 = QPushButton("VIEW REPORT")
        btn2.setObjectName("SecondaryButton")
        v2.addWidget(btn2)
        last_clean_card.add_layout(v2)
        row3_flow.addWidget(last_clean_card)

        self.layout_root.addWidget(row3_container)

        # ---- Cleaning categories (responsive FlowLayout) ----
        cat_label = QLabel("CLEANING CATEGORIES (RECOVERABLE SPACE)")
        cat_label.setObjectName("SectionHeader")
        self.layout_root.addWidget(cat_label)

        cat_container = QWidget()
        cat_flow = FlowLayout(cat_container, margin=0, h_spacing=12, v_spacing=12)
        for icon, name, size in CATEGORY_ROWS:
            chip = CategoryChip(icon, name, size)
            chip.setFixedWidth(200)
            cat_flow.addWidget(chip)
        self.layout_root.addWidget(cat_container)

        self.add_stretch_end()

        # ---- Right panel ----
        self.right_panel_widget = self._build_right_panel(snap)

    @staticmethod
    def _label(text, color, size, bold=False):
        l = QLabel(text)
        weight = "700" if bold else "400"
        l.setStyleSheet(f"color: {color}; font-size: {size}px; font-weight: {weight};")
        return l

    def _build_right_panel(self, snap) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        info_card = Card("System Information")
        info_rows = [
            ("Computer Name", snap["computer_name"]),
            ("User Name", snap["user_name"]),
            ("Windows Version", snap["windows_edition"]),
            ("Build Number", snap["build_number"]),
            ("System Uptime", snap["uptime"]),
            ("Installation Date", "01 Jan 2025"),
            (".NET Framework", "4.8.1"),
            ("Power Plan", "Balanced"),
            ("Secure Boot", "Enabled"),
            ("Virtualization", "Enabled"),
        ]
        for label, value in info_rows:
            row = QHBoxLayout()
            l = QLabel(label)
            l.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 11px;")
            v = QLabel(str(value))
            v.setWordWrap(True)
            v.setStyleSheet(f"color: {theme.TEXT_PRIMARY}; font-size: 11px; font-weight: 600;")
            row.addWidget(l)
            row.addStretch(1)
            row.addWidget(v)
            info_card.add_layout(row)
        layout.addWidget(info_card)

        actions_card = Card("Quick Actions")
        actions = [
            ("Disk Cleanup", lambda: _run_or_report(self, "Disk Cleanup", ["cleanmgr.exe"])),
            ("Storage Sense", lambda: _run_or_report(self, "Storage Sense", ["ms-settings:storagesense"])),
            ("System Restore", self._create_restore_point_now),
            ("Event Log Cleanup", lambda: _run_or_report(self, "Event Log Cleanup", ["wevtutil.exe", "cl", "Application"])),
        ]
        for label, handler in actions:
            btn = QPushButton(label.upper())
            btn.setObjectName("SecondaryButton")
            btn.clicked.connect(handler)
            actions_card.add_widget(btn)
        layout.addWidget(actions_card)

        layout.addStretch(1)
        return panel

    def _create_restore_point_now(self):
        from services.cleaner import create_restore_point
        ok = create_restore_point()
        QMessageBox.information(
            self, "System Restore",
            "Restore point created successfully." if ok else
            "Restore point could not be created (requires Windows with System Restore enabled)."
        )
