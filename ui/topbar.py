"""
ui/topbar.py
============
Persistent top bar. Logo + product name/subtitle on the left (read from
app_config), a segmented icon-over-label action toolbar in the center
(Scan / Clean / Stop / Refresh / Select All / Deselect All / Export
Report), and settings + decorative accent + custom window controls on the
right.

Built with QToolButton (icon-over-text is a first-class QToolButton mode)
rather than cramming "icon\nlabel" into a QPushButton's plain-text string —
that approach can't size the icon glyph independently of the label text
and, at the button widths this toolbar needs, clipped longer labels like
"DESELECT ALL" / "EXPORT REPORT". Emoji icons are rendered once to a
QPixmap/QIcon so QToolButton's normal icon-sizing machinery applies.

The min/max/close buttons here are plain QToolButtons — there is
deliberately NO native title bar, since MainWindow sets
Qt.FramelessWindowHint and this widget supplies the entire top chrome,
including drag-to-move handling.
"""

from PySide6.QtCore import Qt, Signal, QPoint, QSize
from PySide6.QtGui import QPixmap, QPainter, QFont, QIcon
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QToolButton

import app_config
from ui import theme
from ui.widgets.window_control_button import WindowControlButton

TOOLBAR_ACTIONS = [
    ("scan", "🔍", "SCAN"),
    ("clean", "🧹", "CLEAN"),
    ("stop", "⛔", "STOP"),
    ("refresh", "🔄", "REFRESH"),
    ("select_all", "☑", "SELECT ALL"),
    ("deselect_all", "☐", "DESELECT ALL"),
    ("export_report", "⬇", "EXPORT REPORT"),
]


def _emoji_icon(emoji: str, px: int = 40) -> QIcon:
    """Renders a unicode glyph onto a transparent pixmap so it can be used
    as a real QIcon — this lets QToolButton size/lay out the icon
    independently of the label text below it."""
    pixmap = QPixmap(px, px)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.TextAntialiasing)
    font = QFont()
    font.setPointSize(int(px * 0.52))
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignCenter, emoji)
    painter.end()
    return QIcon(pixmap)


class TopBar(QWidget):
    action_triggered = Signal(str)
    settings_clicked = Signal()
    minimize_clicked = Signal()
    maximize_clicked = Signal()
    close_clicked = Signal()
    drag_moved = Signal(QPoint)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TopBar")
        self.setFixedHeight(theme.TOPBAR_HEIGHT)
        self._drag_pos: QPoint | None = None

        root = QHBoxLayout(self)
        root.setContentsMargins(20, 10, 16, 10)
        root.setSpacing(18)

        # ---- Left: logo + title ----
        left = QHBoxLayout()
        left.setSpacing(12)
        logo = QLabel("🛡")
        logo.setStyleSheet(f"font-size: 30px; color: {theme.ACCENT};")
        left.addWidget(logo)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        title = QLabel(f"{app_config.TOOL_NAME.upper()} {app_config.VERSION_DISPLAY}")
        title.setStyleSheet(f"color: {theme.TEXT_PRIMARY}; font-size: 17px; font-weight: 800; letter-spacing: 0.5px;")
        subtitle = QLabel(app_config.PRODUCT_DESCRIPTION.upper()[:52])
        subtitle.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 10px; letter-spacing: 0.5px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        left.addLayout(title_box)

        left_widget = QWidget()
        left_widget.setLayout(left)
        root.addWidget(left_widget)
        root.addStretch(1)

        # ---- Center: action toolbar ----
        center = QHBoxLayout()
        center.setSpacing(8)
        self._action_buttons: dict[str, QToolButton] = {}
        for key, icon, label in TOOLBAR_ACTIONS:
            btn = QToolButton()
            btn.setObjectName("ToolbarAction")
            btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            btn.setIcon(_emoji_icon(icon))
            btn.setIconSize(QSize(24, 24))
            btn.setText(label)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setMinimumSize(128, 62)
            btn.setCheckable(key in ("scan", "clean"))
            btn.clicked.connect(lambda _checked=False, k=key: self.action_triggered.emit(k))
            center.addWidget(btn)
            self._action_buttons[key] = btn
        center_widget = QWidget()
        center_widget.setLayout(center)
        root.addWidget(center_widget)
        root.addStretch(1)

        # ---- Right: settings + custom-painted window controls ----
        # The 3 decorative "accent" glyphs that used to sit here (Problem 3
        # in the build brief: "remove the three unnecessary icons") are
        # gone. Window controls are now WindowControlButton — real
        # QPainter-drawn vector icons with an animated hover glow, not
        # small Unicode glyphs on plain QPushButtons.
        right = QHBoxLayout()
        right.setSpacing(10)

        settings_btn = QPushButton()
        settings_btn.setIcon(_emoji_icon("⚙", 56))
        settings_btn.setIconSize(QSize(28, 28))
        settings_btn.setObjectName("WinBtn")
        settings_btn.setFixedSize(48, 48)
        settings_btn.setStyleSheet(
            f"QPushButton#WinBtn {{ border: 1px solid {theme.BORDER}; border-radius: 24px; }}"
            f"QPushButton#WinBtn:hover {{ border-color: {theme.ACCENT}; background: rgba(34,211,238,0.12); }}"
        )
        settings_btn.setCursor(Qt.PointingHandCursor)
        settings_btn.clicked.connect(self.settings_clicked.emit)
        right.addWidget(settings_btn)

        right.addSpacing(6)

        self.min_btn = WindowControlButton(WindowControlButton.KIND_MINIMIZE, size=46)
        self.min_btn.clicked.connect(self.minimize_clicked.emit)
        right.addWidget(self.min_btn)

        self.max_btn = WindowControlButton(WindowControlButton.KIND_MAXIMIZE, size=46)
        self.max_btn.clicked.connect(self.maximize_clicked.emit)
        right.addWidget(self.max_btn)

        self.close_btn = WindowControlButton(WindowControlButton.KIND_CLOSE, size=46)
        self.close_btn.clicked.connect(self.close_clicked.emit)
        right.addWidget(self.close_btn)

        right_widget = QWidget()
        right_widget.setLayout(right)
        root.addWidget(right_widget)

    def set_maximized(self, is_maximized: bool):
        """Swaps the maximize button's icon to the 'restore' glyph while
        maximized, matching standard window-manager conventions."""
        self.max_btn.set_kind(WindowControlButton.KIND_RESTORE if is_maximized else WindowControlButton.KIND_MAXIMIZE)

    def set_active_action(self, key: str, active: bool):
        if key in self._action_buttons:
            self._action_buttons[key].setChecked(active)

    def action_button(self, key: str):
        return self._action_buttons.get(key)

    # ------------------------------------------------------------------
    # Window drag handling — no native title bar exists, so this widget
    # must implement move-by-drag itself.
    # ------------------------------------------------------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.LeftButton:
            delta = event.globalPosition().toPoint() - self._drag_pos
            self.drag_moved.emit(delta)
            self._drag_pos = event.globalPosition().toPoint()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.maximize_clicked.emit()
        super().mouseDoubleClickEvent(event)
