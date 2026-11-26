"""
ui/sidebar.py
=============
Fixed-width left sidebar: icon + label nav rows, active item filled with
cyan + left accent border, and a footer with a slowly-rotating hexagon/
radar logo graphic for the "alive" tech feel (QPropertyAnimation on a
QTimer-driven rotation).
"""

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QButtonGroup, QLabel, QFrame

import app_config
from ui import theme

NAV_ITEMS = [
    ("dashboard", "🏠", "Dashboard"),
    ("quick_clean", "⚡", "Quick Clean"),
    ("advanced_clean", "▦", "Advanced Clean"),
    ("expert_clean", "☢", "Expert Clean"),
    ("privacy", "🛡", "Privacy"),
    ("browsers", "🌐", "Browsers"),
    ("maintenance", "🔧", "Maintenance"),
    ("storage", "🗄", "Storage"),
    ("settings", "⚙", "Settings"),
    ("about", "ℹ", "About"),
]


class RotatingLogo(QWidget):
    """Small decorative hexagon/radar graphic, slowly rotating."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(72, 72)
        self._angle = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(60)

    def _tick(self):
        self._angle = (self._angle + 1) % 360
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(self.width() / 2, self.height() / 2)

        pen = QPen(QColor(theme.ACCENT_DIM))
        pen.setWidth(1)
        painter.setPen(pen)
        for r in (34, 26, 18):
            painter.drawEllipse(-r, -r, r * 2, r * 2)

        painter.rotate(self._angle)
        pen2 = QPen(QColor(theme.ACCENT))
        pen2.setWidth(2)
        painter.setPen(pen2)
        painter.drawLine(0, -30, 0, -18)
        painter.drawLine(0, 18, 0, 30)
        painter.drawLine(-30, 0, -18, 0)
        painter.drawLine(18, 0, 30, 0)

        painter.setBrush(QColor(theme.ACCENT))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(-4, -4, 8, 8)
        painter.end()


class Sidebar(QWidget):
    page_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(theme.SIDEBAR_WIDTH)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 12, 0, 12)
        layout.setSpacing(2)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons: dict[str, QPushButton] = {}

        for key, icon, label in NAV_ITEMS:
            btn = QPushButton(f"  {icon}   {label}")
            btn.setObjectName("NavButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setMinimumHeight(38)
            btn.clicked.connect(lambda _checked=False, k=key: self.page_changed.emit(k))
            self.group.addButton(btn)
            self.buttons[key] = btn
            layout.addWidget(btn)

        layout.addStretch(1)

        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setStyleSheet(f"background-color: {theme.BORDER}; max-height: 1px;")
        layout.addWidget(divider)

        footer = QVBoxLayout()
        footer.setAlignment(Qt.AlignHCenter)
        footer.setSpacing(4)
        footer.addWidget(RotatingLogo(), 0, Qt.AlignHCenter)
        brand = QLabel(f"{app_config.TOOL_NAME.upper()}\n{app_config.VERSION_DISPLAY}")
        brand.setAlignment(Qt.AlignHCenter)
        brand.setStyleSheet(f"color: {theme.ACCENT}; font-size: 10px; font-weight: 700; letter-spacing: 1px;")
        footer.addWidget(brand)
        layout.addLayout(footer)

        self.set_active("dashboard")

    def set_active(self, key: str):
        if key in self.buttons:
            self.buttons[key].setChecked(True)
