"""
ui/pages/advanced_clean.py
============================
Advanced Clean: deeper category list than Quick Clean, plus an
"ANALYZE AGAIN" header action, Category Details donut, Risk Level legend,
per-row Description/Location cards, and a "Skip files larger than [N] GB"
option.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QCheckBox, QComboBox

from ui import theme
from ui.widgets.cyber_checkbox import CyberCheckBox
from ui.pages.base_page import BasePage
from ui.widgets.card import Card
from ui.widgets.donut_gauge import DonutGauge

# Advanced Clean = "Deep System Cleanup" tier. Windows Temp, User Temp,
# Prefetch, Recycle Bin, Thumbnail Cache, Delivery Optimization Cache and
# DirectX Shader Cache deliberately do NOT appear here — they live only in
# Quick Clean (see Problem 2 in the build brief: duplicate-category audit).
CATEGORIES = [
    dict(scan_key="windows_update_cleanup", icon="🔄", name="Windows Update Cleanup", desc="Old downloaded update installer files",
         risk="LOW", note="SAFE TO CLEAN",
         location="C:\\Windows\\SoftwareDistribution\\Download"),
    dict(scan_key="memory_dumps", icon="📝", name="Memory Dumps", desc="System memory dump files",
         risk="MEDIUM", note="RECOMMENDED",
         location="C:\\Windows\\Minidump"),
    dict(scan_key="error_reports", icon="⚠", name="Windows Error Reports", desc="Windows error reporting files",
         risk="LOW", note="SAFE TO CLEAN",
         location="%LocalAppData%\\Microsoft\\Windows\\WER"),
    dict(scan_key="upgrade_logs", icon="📋", name="Upgrade Logs", desc="Windows upgrade log files",
         risk="LOW", note="SAFE TO CLEAN",
         location="C:\\Windows\\Panther"),
    dict(scan_key="event_logs", icon="📜", name="Event Logs", desc="Application/System/Setup/PowerShell logs — Security log is never touched",
         risk="MEDIUM", note="RECOMMENDED",
         location="C:\\Windows\\System32\\winevt\\Logs (via wevtutil, official tool)"),
    dict(scan_key="windows_store_cache", icon="🏬", name="Windows Store Cache", desc="Resets Store cache via the official wsreset.exe tool — does not touch any app data or registrations",
         risk="LOW", note="SAFE TO CLEAN",
         location="Uses wsreset.exe — no direct file access"),
    dict(scan_key="softwaredistribution_cache", icon="📦", name="SoftwareDistribution Cache", desc="Full Windows Update cache reset (stops/restarts the Windows Update service)",
         risk="MEDIUM", note="RECOMMENDED",
         location="C:\\Windows\\SoftwareDistribution"),
]


class AdvancedCleanPage(BasePage):
    def __init__(self, parent=None, status_bar=None):
        super().__init__(parent, status_bar=status_bar)

        header_row = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(4)
        t_row = QHBoxLayout()
        icon_label = QLabel("▦")
        icon_label.setStyleSheet(f"font-size: 20px; color: {theme.ACCENT};")
        t_row.addWidget(icon_label)
        title_label = QLabel("ADVANCED CLEAN")
        title_label.setObjectName("PageTitle")
        t_row.addWidget(title_label)
        title_box.addLayout(t_row)
        subtitle = QLabel("Deep scan and clean unnecessary files to free up disk space and improve system performance.")
        subtitle.setObjectName("PageSubtitle")
        title_box.addWidget(subtitle)
        header_row.addLayout(title_box)
        header_row.addStretch(1)
        analyze_btn = QPushButton("🔄  ANALYZE AGAIN")
        analyze_btn.setObjectName("SecondaryButton")
        analyze_btn.clicked.connect(self.on_scan)
        header_row.addWidget(analyze_btn, 0, Qt.AlignTop)
        self.layout_root.addLayout(header_row)

        table = self.setup_scan_clean(CATEGORIES, note_header="RECOMMENDATION")
        table.setMinimumHeight(460)
        table.selection_changed.connect(self._update_footer)
        self.layout_root.addWidget(table)

        self.footer_btn = self.build_footer(
            [("Total Selected", "8,742 Files"), ("Total Size", "8.74 GB")],
            "CLEAN SELECTED",
            on_click=self.on_clean,
        )

        self.right_panel_widget = self._build_right_panel()

    def _update_footer(self):
        pass  # totals are shown live via row_data; footer redraw kept simple for this page

    def _build_right_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        cat_card = Card("Category Details")
        cv = QVBoxLayout()
        cv.setAlignment(Qt.AlignHCenter)
        segments = [
            ("Windows", 3.61, theme.ACCENT),
            ("User Files", 1.94, "#7c3aed"),
            ("System", 2.21, theme.STATUS_MEDIUM),
            ("Applications", 0.98, theme.STATUS_SUCCESS),
        ]
        donut = DonutGauge(segments=segments, center_text="8.74\nGB", ring_width=12)
        donut.setFixedSize(150, 150)
        cv.addWidget(donut, 0, Qt.AlignHCenter)
        cat_card.add_layout(cv)
        for label, value, color in segments:
            row = QHBoxLayout()
            dot = QLabel("●")
            dot.setStyleSheet(f"color: {color}; font-size: 10px;")
            row.addWidget(dot)
            row.addWidget(self._label(label))
            row.addStretch(1)
            row.addWidget(self._label(f"{value:.2f} GB"))
            cat_card.add_layout(row)
        layout.addWidget(cat_card)

        risk_card = Card("Risk Level Information")
        for level, text, color in (
            ("LOW", "Very safe to clean. No impact on system.", theme.STATUS_LOW),
            ("MEDIUM", "Generally safe. Review before cleaning.", theme.STATUS_MEDIUM),
            ("HIGH", "Potential impact. Review carefully.", theme.STATUS_HIGH),
        ):
            row = QHBoxLayout()
            lvl = QLabel(level)
            lvl.setFixedWidth(56)
            lvl.setStyleSheet(f"color: {color}; font-weight: 700; font-size: 11px;")
            row.addWidget(lvl)
            desc = self._label(text)
            row.addWidget(desc, 1)
            risk_card.add_layout(row)
        layout.addWidget(risk_card)

        self.desc_card = Card("Description")
        self.desc_icon_label = self._label("📁  Windows Temp", theme.TEXT_PRIMARY)
        self.desc_card.add_widget(self.desc_icon_label)
        self.desc_text_label = self._label(CATEGORIES[0]["desc"] + ". This category is safe to clean.")
        self.desc_card.add_widget(self.desc_text_label)
        layout.addWidget(self.desc_card)

        self.loc_card = Card("Location")
        self.loc_label = self._label(CATEGORIES[0]["location"])
        self.loc_card.add_widget(self.loc_label)
        view_all = QPushButton("View All (12)")
        view_all.setObjectName("SecondaryButton")
        self.loc_card.add_widget(view_all)
        layout.addWidget(self.loc_card)

        options_card = Card("Options")
        self._option_row(options_card, "Create System Restore Point (Recommended)", True,
                          lambda s: setattr(self, "_create_restore_point", bool(s)))
        self._option_row(options_card, "Shutdown running applications (if required)", False)

        skip_row = QHBoxLayout()
        skip_cb = CyberCheckBox()
        skip_row.addWidget(skip_cb)
        skip_row.addWidget(self._label("Skip files larger than"))
        size_box = QComboBox()
        size_box.addItems(["1", "2", "5", "10"])
        size_box.setFixedWidth(60)
        skip_row.addWidget(size_box)
        unit_box = QComboBox()
        unit_box.addItems(["GB", "MB"])
        unit_box.setFixedWidth(60)
        skip_row.addWidget(unit_box)

        def _apply_skip():
            if skip_cb.isChecked():
                val = float(size_box.currentText())
                self._skip_larger_than_gb = val if unit_box.currentText() == "GB" else val / 1024
            else:
                self._skip_larger_than_gb = None

        skip_cb.stateChanged.connect(lambda _s: _apply_skip())
        size_box.currentTextChanged.connect(lambda _t: _apply_skip())
        unit_box.currentTextChanged.connect(lambda _t: _apply_skip())
        options_card.add_layout(skip_row)
        layout.addWidget(options_card)

        layout.addStretch(1)
        return panel

    @staticmethod
    def _option_row(card: Card, label: str, checked: bool, on_change=None) -> QCheckBox:
        row = QHBoxLayout()
        cb = CyberCheckBox()
        cb.setChecked(checked)
        if on_change:
            cb.stateChanged.connect(on_change)
        row.addWidget(cb)
        text = QLabel(label)
        text.setWordWrap(True)
        text.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 11px;")
        row.addWidget(text, 1)
        card.add_layout(row)
        return cb

    @staticmethod
    def _label(text: str, color: str = theme.TEXT_SECONDARY) -> QLabel:
        l = QLabel(text)
        l.setWordWrap(True)
        l.setStyleSheet(f"color: {color}; font-size: 11px;")
        return l
