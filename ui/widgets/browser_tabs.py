"""
ui/widgets/browser_tabs.py
===========================
Tab-style selector row for the Browsers page (Google Chrome / Mozilla
Firefox / Microsoft Edge), implemented as a QButtonGroup of checkable
QPushButtons styled to look like tabs — deliberately NOT a QTabWidget,
since Qt's default tab chrome doesn't match this look even after QSS
overrides.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QButtonGroup, QVBoxLayout, QLabel


class BrowserTabs(QWidget):
    tab_changed = Signal(str)

    def __init__(self, browsers: list[tuple[str, str, str]], parent=None):
        """browsers: list of (key, icon, display_name)"""
        super().__init__(parent)
        self._keys = [b[0] for b in browsers]
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons: dict[str, QPushButton] = {}

        for i, (key, icon, name) in enumerate(browsers):
            btn = QPushButton()
            btn.setCheckable(True)
            btn.setMinimumHeight(60)
            btn.setMinimumWidth(190)
            btn.setText(f"{icon}   {name}")
            btn.setStyleSheet(self._style(False))
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _checked, k=key: self._on_click(k))
            self.group.addButton(btn, i)
            self.buttons[key] = btn
            layout.addWidget(btn)

        layout.addStretch(1)
        if browsers:
            self.buttons[browsers[0][0]].setChecked(True)
            self.buttons[browsers[0][0]].setStyleSheet(self._style(True))

    def _on_click(self, key: str):
        for k, btn in self.buttons.items():
            btn.setStyleSheet(self._style(k == key))
        self.tab_changed.emit(key)

    @staticmethod
    def _style(active: bool) -> str:
        if active:
            return (
                "QPushButton { background: rgba(34,211,238,0.14); border: 1px solid #22d3ee;"
                " border-radius: 6px; color: #5eead4; font-size: 12px; font-weight: 700;"
                " text-align: left; padding: 6px 14px; }"
            )
        return (
            "QPushButton { background: #0c111c; border: 1px solid #173042;"
            " border-radius: 6px; color: #7b93a3; font-size: 12px; font-weight: 600;"
            " text-align: left; padding: 6px 14px; }"
            "QPushButton:hover { border-color: #1f4a5e; color: #e7f6fb; }"
        )
