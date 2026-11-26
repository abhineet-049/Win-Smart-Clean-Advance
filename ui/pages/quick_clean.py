"""
ui/pages/quick_clean.py
========================
Quick Clean: one-click cleaning of common junk files. Uses BasePage's
shared scan/clean plumbing (setup_scan_clean) wired to a real background
scan of actual temp/cache folders on disk.
"""

import datetime as dt

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QCheckBox

from ui import theme
from ui.widgets.cyber_checkbox import CyberCheckBox
from ui.pages.base_page import BasePage
from ui.widgets.card import Card
from ui.widgets.stat_card import StatCard
from ui.widgets.donut_gauge import DonutGauge
from ui.widgets.toggle_switch import ToggleSwitch

# Quick Clean = "Safe & Recommended" tier only. Windows Update Cleanup and
# Windows Temp deliberately do NOT both appear here and in Advanced Clean —
# see Problem 2 in the build brief (duplicate-category audit). Windows Temp
# lives ONLY here; Windows Update Cleanup lives ONLY in Advanced Clean.
CATEGORIES = [
    dict(scan_key="windows_temp", icon="📁", name="Windows Temp", desc="Temporary files created by Windows",
         risk="LOW", note="Safe to clean"),
    dict(scan_key="user_temp", icon="👤", name="User Temp", desc="Temporary files created by current user",
         risk="LOW", note="Safe to clean"),
    dict(scan_key="recycle_bin", icon="🗑", name="Recycle Bin", desc="Files and folders in Recycle Bin",
         risk="LOW", note="Safe to clean"),
    dict(scan_key="recent_files", icon="📄", name="Recent Files", desc="Recently accessed files list",
         risk="LOW", note="Safe to clean"),
    dict(scan_key="prefetch", icon="▦", name="Prefetch", desc="Regenerable .pf trace files only — Layout.ini and the folder itself are never touched",
         risk="LOW", note="Safe to clean"),
    dict(scan_key="thumbnail_cache", icon="🖼", name="Thumbnail Cache", desc="Cached thumbnails",
         risk="LOW", note="Safe to clean"),
    dict(scan_key="browser_cache", icon="🌐", name="Browser Cache", desc="Cache from all detected installed browsers",
         risk="LOW", note="Safe to clean"),
    dict(scan_key="directx_shader_cache", icon="🎮", name="DirectX Shader Cache", desc="DirectX shader cache files",
         risk="LOW", note="Safe to clean"),
    dict(scan_key="delivery_optimization", icon="📦", name="Delivery Optimization Cache", desc="Delivery optimization temporary files",
         risk="LOW", note="Safe to clean"),
]


class QuickCleanPage(BasePage):
    def __init__(self, parent=None, status_bar=None):
        super().__init__(parent, status_bar=status_bar)
        self.build_header("⚡", "Quick Clean", "Quickly clean common junk files and free up disk space with one click.")

        # ---- Stat row ----
        stats_row = QHBoxLayout()
        stats_row.setSpacing(14)
        self.items_found_card = StatCard("📄", "Items Found", "8,742", caption="Files")
        self.est_space_card = StatCard("📊", "Estimated Space", "2.34 GB", caption="Recoverable")
        self.risk_card = StatCard("🛡", "Registered Items", "0", caption="No Risk Items")
        self.last_scan_card = StatCard("📅", "Last Scan", "Today, 10:45 AM", caption="Quick Clean")
        for c in (self.items_found_card, self.est_space_card, self.risk_card, self.last_scan_card):
            stats_row.addWidget(c)
        self.layout_root.addLayout(stats_row)

        # ---- Table ----
        section = QLabel("ITEMS TO CLEAN")
        section.setObjectName("SectionHeader")
        self.layout_root.addWidget(section)

        table = self.setup_scan_clean(CATEGORIES, note_header="RECOMMENDATION")
        table.setMinimumHeight(420)
        table.selection_changed.connect(self._update_footer_and_donut)
        self.layout_root.addWidget(table)

        # ---- Footer ----
        self.footer_btn = self.build_footer(
            [("Total Selected", "8,742 Files"), ("Total Size", "2.34 GB")],
            "CLEAN NOW",
            on_click=self.on_clean,
        )

        self._on_scan_done_cb = self._update_footer_and_donut
        self.right_panel_widget = self._build_right_panel()
        self._update_footer_and_donut()

    # ------------------------------------------------------------------
    def _update_footer_and_donut(self):
        checked = self.table.checked_rows() if self.table else []
        total_files = 0
        total_bytes = 0.0
        for i in checked:
            row = self._row_data[i]
            files_str = str(row["files"]).replace(",", "")
            if files_str.isdigit():
                total_files += int(files_str)
        self.items_found_card.set_value(f"{total_files:,}")

        if hasattr(self, "profile_gauge"):
            pct = min(100, int(len(checked) / max(len(self._categories), 1) * 100))
            self.profile_gauge.set_value(pct, center_text=f"{pct}%")

    def _build_right_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        profile_card = Card("Quick Clean Profile")
        pv = QVBoxLayout()
        pv.setAlignment(Qt.AlignHCenter)
        self.profile_gauge = DonutGauge(value=100, center_text="⚡", ring_width=10)
        self.profile_gauge.setFixedSize(150, 150)
        pv.addWidget(self.profile_gauge, 0, Qt.AlignHCenter)
        pv.addWidget(self._caption("Fast and safe cleaning of common junk files."), 0, Qt.AlignHCenter)
        profile_card.add_layout(pv)
        layout.addWidget(profile_card)

        desc_card = Card("Description")
        desc_card.add_widget(self._caption(
            "This will clean temporary files, caches, recycle bin and other "
            "safe items that are not required by the system or applications."
        ))
        desc_card.add_widget(self._caption("🛡  This process is safe and recommended.", color=theme.STATUS_SUCCESS))
        layout.addWidget(desc_card)

        donut_card = Card("Space Recovery Breakdown")
        dv = QVBoxLayout()
        dv.setAlignment(Qt.AlignHCenter)
        segments = [
            ("Temp Files", 1.24, theme.ACCENT),
            ("Recycle Bin", 2.18, "#7c3aed"),
            ("Update Cleanup", 1.91, theme.STATUS_MEDIUM),
            ("Cache Files", 0.56, theme.STATUS_SUCCESS),
            ("Other Files", 0.34, "#ec4899"),
        ]
        donut = DonutGauge(segments=segments, center_text="2.34\nGB", ring_width=12)
        donut.setFixedSize(150, 150)
        dv.addWidget(donut, 0, Qt.AlignHCenter)
        donut_card.add_layout(dv)
        for label, value, color in segments:
            row = QHBoxLayout()
            dot = QLabel("●")
            dot.setStyleSheet(f"color: {color}; font-size: 10px;")
            row.addWidget(dot)
            row.addWidget(self._caption(label))
            row.addStretch(1)
            row.addWidget(self._caption(f"{value:.2f} GB"))
            donut_card.add_layout(row)
        layout.addWidget(donut_card)

        options_card = Card("Options")
        self.restore_point_cb = self._option_row(options_card, "Create System Restore Point (Recommended)", True)
        self.shutdown_apps_cb = self._option_row(options_card, "Shutdown running applications (if required)", False)
        self.autoclose_cb = self._option_row(options_card, "Automatically close program after cleaning", False)
        self.restore_point_cb.stateChanged.connect(
            lambda s: setattr(self, "_create_restore_point", bool(s))
        )
        layout.addWidget(options_card)

        layout.addStretch(1)
        return panel

    @staticmethod
    def _option_row(card: Card, label: str, checked: bool) -> QCheckBox:
        row = QHBoxLayout()
        cb = CyberCheckBox()
        cb.setChecked(checked)
        row.addWidget(cb)
        text = QLabel(label)
        text.setWordWrap(True)
        text.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 11px;")
        row.addWidget(text, 1)
        card.add_layout(row)
        return cb

    @staticmethod
    def _caption(text: str, color: str = theme.TEXT_SECONDARY) -> QLabel:
        l = QLabel(text)
        l.setWordWrap(True)
        l.setStyleSheet(f"color: {color}; font-size: 11px;")
        l.setAlignment(Qt.AlignCenter)
        return l
