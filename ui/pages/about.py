"""
ui/pages/about.py
===================
About page. Every piece of text here is read from app_config so rebranding
or bumping the version only ever requires editing app_config.py.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton

import app_config
from ui import theme
from ui.pages.base_page import BasePage
from ui.widgets.card import Card


class AboutPage(BasePage):
    def __init__(self, parent=None, status_bar=None):
        super().__init__(parent, status_bar=status_bar)
        self.build_header("ℹ", "About", "Application version, developer information, license and support.")

        hero_card = Card()
        hero = QVBoxLayout()
        hero.setAlignment(Qt.AlignHCenter)
        logo = QLabel("🛡")
        logo.setStyleSheet(f"font-size: 48px; color: {theme.ACCENT};")
        hero.addWidget(logo, 0, Qt.AlignHCenter)

        name = QLabel(app_config.ABOUT_TITLE)
        name.setStyleSheet(f"color: {theme.TEXT_PRIMARY}; font-size: 20px; font-weight: 800; letter-spacing: 1px;")
        hero.addWidget(name, 0, Qt.AlignHCenter)

        tagline = QLabel(app_config.SLOGAN)
        tagline.setStyleSheet(f"color: {theme.ACCENT}; font-size: 12px; font-weight: 600;")
        hero.addWidget(tagline, 0, Qt.AlignHCenter)

        short_use = QLabel(app_config.ABOUT_TOOL_USE_SHORT)
        short_use.setWordWrap(True)
        short_use.setAlignment(Qt.AlignHCenter)
        short_use.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 12px;")
        hero.addWidget(short_use)

        hero_card.add_layout(hero)
        self.layout_root.addWidget(hero_card)

        details_card = Card("Product Details")
        for label, value in (
            ("Version", f"{app_config.VERSION} ({app_config.VERSION_DISPLAY})"),
            ("Edition", app_config.EDITION),
            ("Build Number", app_config.BUILD_NUMBER),
            ("Release Date", app_config.RELEASE_DATE),
        ):
            details_card.add_layout(self._row(label, value))
        self.layout_root.addWidget(details_card)

        dev_card = Card("Developer & Publisher")
        dev_card.add_widget(self._plain(app_config.ABOUT_DEVELOPED_BY, bold=True))
        dev_card.add_widget(self._plain(app_config.ABOUT_DEVELOPER_LINE))
        self.layout_root.addWidget(dev_card)

        desc_card = Card("About This Tool")
        desc_card.add_widget(self._plain(app_config.ABOUT_DESCRIPTION))
        self.layout_root.addWidget(desc_card)

        links_card = Card("Support & Legal")
        links_card.add_layout(self._row("Website", app_config.WEBSITE))
        links_card.add_layout(self._row("Support Email", app_config.SUPPORT_EMAIL))
        links_card.add_layout(self._row("License", app_config.LICENSE))
        links_card.add_layout(self._row("Application GUID", app_config.APPLICATION_GUID))
        self.layout_root.addWidget(links_card)

        copyright_label = QLabel(app_config.COPYRIGHT)
        copyright_label.setAlignment(Qt.AlignCenter)
        copyright_label.setStyleSheet(f"color: {theme.TEXT_MUTED}; font-size: 10px; padding: 8px;")
        self.layout_root.addWidget(copyright_label)

        self.add_stretch_end()
        self.right_panel_widget = QWidget()

    @staticmethod
    def _row(label: str, value: str) -> QHBoxLayout:
        row = QHBoxLayout()
        l = QLabel(label)
        l.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 11px;")
        v = QLabel(value)
        v.setWordWrap(True)
        v.setStyleSheet(f"color: {theme.TEXT_PRIMARY}; font-size: 11px; font-weight: 600;")
        row.addWidget(l)
        row.addStretch(1)
        row.addWidget(v)
        return row

    @staticmethod
    def _plain(text: str, bold: bool = False) -> QLabel:
        l = QLabel(text)
        l.setWordWrap(True)
        weight = "700" if bold else "400"
        l.setStyleSheet(f"color: {theme.TEXT_PRIMARY if bold else theme.TEXT_SECONDARY}; font-size: 12px; font-weight: {weight};")
        return l
