"""
ui/dialogs/cyber_dialog.py
============================
Shared frameless "neon cyber" dialog shell used by ChangePasswordDialog,
EnterPasswordDialog and TaskCompleteDialog, matching the reference
screenshots: dark rounded panel, glowing cyan border, small diagonal
corner accent brackets, and a borderless X close button top-right.

Built once here rather than duplicated per-dialog, the same way DonutGauge
is built once and reused across pages.
"""

from PySide6.QtCore import Qt, QRectF, QPoint
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QWidget

from ui import theme


class CyberDialog(QDialog):
    def __init__(self, parent=None, width: int = 480):
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self._panel_width = width
        self._drag_pos: QPoint | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 22, 22, 22)

        top_row = QHBoxLayout()
        top_row.addStretch(1)
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(28, 28)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; color: {theme.ACCENT}; font-size: 15px; }}"
            f"QPushButton:hover {{ color: {theme.STATUS_HIGH}; }}"
        )
        close_btn.clicked.connect(self.reject)
        top_row.addWidget(close_btn)
        outer.addLayout(top_row)

        self.content_layout = QVBoxLayout()
        self.content_layout.setContentsMargins(28, 4, 28, 20)
        self.content_layout.setSpacing(14)
        outer.addLayout(self.content_layout)

        self.setLayout(outer)
        self.setMinimumWidth(width)

    # ------------------------------------------------------------------
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(2, 2, self.width() - 4, self.height() - 4)
        radius = 14

        # outer soft glow (a few translucent strokes growing outward)
        for i, alpha in enumerate((18, 34, 60)):
            glow_pen = QPen(QColor(theme.ACCENT))
            glow_pen.setWidthF(1.0)
            c = QColor(theme.ACCENT)
            c.setAlpha(alpha)
            glow_pen.setColor(c)
            painter.setPen(glow_pen)
            painter.setBrush(Qt.NoBrush)
            grow = (3 - i) * 2
            painter.drawRoundedRect(rect.adjusted(-grow, -grow, grow, grow), radius + grow, radius + grow)

        # panel background
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(8, 12, 20, 245))
        painter.drawRoundedRect(rect, radius, radius)

        # crisp border
        border_pen = QPen(QColor(theme.ACCENT))
        border_pen.setWidthF(1.4)
        painter.setPen(border_pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(rect, radius, radius)

        # corner accent brackets
        bracket_pen = QPen(QColor(theme.ACCENT_BRIGHT))
        bracket_pen.setWidthF(2.2)
        painter.setPen(bracket_pen)
        bl = 18
        x0, y0, x1, y1 = rect.left(), rect.top(), rect.right(), rect.bottom()
        # top-left
        painter.drawLine(int(x0), int(y0 + bl), int(x0), int(y0 + 4))
        painter.drawLine(int(x0 + 4), int(y0), int(x0 + bl), int(y0))
        # top-right
        painter.drawLine(int(x1), int(y0 + bl), int(x1), int(y0 + 4))
        painter.drawLine(int(x1 - 4), int(y0), int(x1 - bl), int(y0))
        # bottom-left
        painter.drawLine(int(x0), int(y1 - bl), int(x0), int(y1 - 4))
        painter.drawLine(int(x0 + 4), int(y1), int(x0 + bl), int(y1))
        # bottom-right
        painter.drawLine(int(x1), int(y1 - bl), int(x1), int(y1 - 4))
        painter.drawLine(int(x1 - 4), int(y1), int(x1 - bl), int(y1))

        painter.end()

    # ------------------------------------------------------------------
    # Drag-to-move, since the dialog is frameless
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        super().mouseReleaseEvent(event)
