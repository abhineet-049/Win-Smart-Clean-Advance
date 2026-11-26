"""
ui/pages/privacy.py
====================
Privacy Cleaner: clears traces of user activity (clipboard, run/search
history, jump lists, recent documents, activity history, etc). Most of
these categories require Windows registry / API access to enumerate
precisely (see services.scanner.NEEDS_WINDOWS_API), so real folder-based
scanning is used wherever a real path exists, with a graceful placeholder
note otherwise — consistent with the "use placeholder data only where a
real Windows API equivalent would require significant extra scope" brief.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QCheckBox

from ui import theme
from ui.widgets.cyber_checkbox import CyberCheckBox
from ui.pages.base_page import BasePage
from ui.widgets.card import Card
from ui.widgets.stat_card import StatCard
from ui.widgets.donut_gauge import DonutGauge

# Privacy — deduplicated per Problem 2 in the build brief. Previously this
# list had 10 rows, several of which were duplicate mappings of the same
# underlying folder (e.g. explorer_history and thumbnail_cache both pointed
# at the same Explorer cache path). Now: exactly 5 items, each backed by
# its own real, narrowly-scoped mechanism (see services/registry_safe.py
# and services/cleaner.py for clipboard_history / search_history /
# explorer_history's real implementations).
CATEGORIES = [
    dict(scan_key="activity_history", icon="🕒", name="Windows History", desc="Activity history / timeline data",
         risk="LOW", note="Clears activity history"),
    dict(scan_key="recent_documents", icon="📄", name="Recent Documents", desc="Recently opened documents",
         risk="LOW", note="Clears recent documents"),
    dict(scan_key="clipboard_history", icon="📋", name="Clipboard History", desc="Clipboard history (via official Windows API)",
         risk="LOW", note="Clears clipboard history"),
    dict(scan_key="search_history", icon="🔍", name="Search History", desc="Explorer search-box history (WordWheelQuery)",
         risk="LOW", note="Clears search history"),
    dict(scan_key="explorer_history", icon="📁", name="Explorer History", desc="Explorer address-bar typed-path history (TypedPaths)",
         risk="LOW", note="Clears explorer history"),
]


class PrivacyPage(BasePage):
    def __init__(self, parent=None, status_bar=None):
        super().__init__(parent, status_bar=status_bar)
        self.build_header("🛡", "Privacy Cleaner", "Protect your privacy by removing traces of your activities and browsing history.")

        stats_row = QHBoxLayout()
        stats_row.setSpacing(14)
        self.found_card = StatCard("👆", "Privacy Items Found", "6,732", caption="Items")
        self.space_card = StatCard("📊", "Estimated Space", "1.42 GB", caption="Recoverable")
        self.risk_card = StatCard("🛡", "Risk Level", "LOW", caption="Safe to clean")
        self.scan_card = StatCard("📅", "Last Scan", "Today, 10:45 AM", caption="Privacy Scan")
        for c in (self.found_card, self.space_card, self.risk_card, self.scan_card):
            stats_row.addWidget(c)
        self.layout_root.addLayout(stats_row)

        section = QLabel("ITEMS TO CLEAN")
        section.setObjectName("SectionHeader")
        self.layout_root.addWidget(section)

        table = self.setup_scan_clean(CATEGORIES, note_header="DESCRIPTION")
        table.setMinimumHeight(420)
        self.layout_root.addWidget(table)

        self.footer_btn = self.build_footer(
            [("Total Items", "6,732 Items"), ("Total Size", "1.42 GB")],
            "CLEAN NOW",
            on_click=self.on_clean,
        )

        self.right_panel_widget = self._build_right_panel()

    def _build_right_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        overview_card = Card("Privacy Overview")
        ov = QVBoxLayout()
        ov.setAlignment(Qt.AlignHCenter)
        segments = [
            ("Clipboard", 0.012, theme.ACCENT),
            ("Run History", 0.056, "#7c3aed"),
            ("Search History", 0.246, theme.STATUS_SUCCESS),
            ("Explorer History", 0.078, theme.STATUS_MEDIUM),
            ("Jump Lists", 0.035, "#ec4899"),
            ("Others", 0.994, "#3b82f6"),
        ]
        donut = DonutGauge(segments=segments, center_text="1.42\nGB", ring_width=12)
        donut.setFixedSize(150, 150)
        ov.addWidget(donut, 0, Qt.AlignHCenter)
        overview_card.add_layout(ov)
        for label, value, color in segments:
            row = QHBoxLayout()
            dot = QLabel("●")
            dot.setStyleSheet(f"color: {color}; font-size: 10px;")
            row.addWidget(dot)
            row.addWidget(self._label(label))
            row.addStretch(1)
            row.addWidget(self._label(f"{value * 1024:.0f} MB" if value < 1 else f"{value:.2f} GB"))
            overview_card.add_layout(row)
        layout.addWidget(overview_card)

        risk_card = Card("Risk Level Information")
        risk_card.add_widget(self._label(
            "All privacy items listed here are safe to remove and will not affect your system.",
            theme.TEXT_SECONDARY,
        ))
        risk_row = QHBoxLayout()
        risk_row.addWidget(self._label("Risk Level:"))
        low = QLabel("LOW")
        low.setStyleSheet(f"color: {theme.STATUS_LOW}; font-weight: 700; font-size: 11px;")
        risk_row.addWidget(low)
        risk_row.addStretch(1)
        risk_card.add_layout(risk_row)
        layout.addWidget(risk_card)

        desc_card = Card("Description")
        desc_card.add_widget(self._label(
            "Privacy Cleaner removes traces of your activities to protect your personal "
            "data and maintain your privacy. This process is safe and recommended."
        ))
        layout.addWidget(desc_card)

        options_card = Card("Options")
        self._option_row(options_card, "Create System Restore Point (Recommended)", True,
                          lambda s: setattr(self, "_create_restore_point", bool(s)))
        self._option_row(options_card, "Close running applications (if required)", False)
        self._option_row(options_card, "Shut down running applications (if required)", False)
        layout.addWidget(options_card)

        layout.addStretch(1)
        return panel

    @staticmethod
    def _option_row(card: Card, label: str, checked: bool, on_change=None):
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
