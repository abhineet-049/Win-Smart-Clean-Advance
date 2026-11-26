"""
ui/widgets/window_control_button.py
======================================
Custom-painted minimize/maximize-restore/close buttons — replacing the
small Unicode-glyph QPushButtons that Problem 3 called out as "too small"
and "not matching the Sci-Fi UI theme."

Icons are hand-drawn with QPainter (crisp vector lines), not font glyphs,
so they render identically everywhere and can be sized independently of
any font. Hover state animates a glow-ring opacity via QPropertyAnimation
for a real (not just instant-swap) hover transition.
"""

from PySide6.QtCore import Qt, QRectF, Property, QPropertyAnimation, QEasingCurve, Signal
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import QAbstractButton

from ui import theme


class WindowControlButton(QAbstractButton):
    KIND_MINIMIZE = "minimize"
    KIND_MAXIMIZE = "maximize"
    KIND_RESTORE = "restore"
    KIND_CLOSE = "close"

    def __init__(self, kind: str, size: int = 46, parent=None):
        super().__init__(parent)
        self._kind = kind
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)
        self._hover_glow = 0.0

        self._anim = QPropertyAnimation(self, b"hover_glow", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def _get_glow(self):
        return self._hover_glow

    def _set_glow(self, value):
        self._hover_glow = value
        self.update()

    hover_glow = Property(float, _get_glow, _set_glow)

    def enterEvent(self, event):
        self._anim.stop()
        self._anim.setStartValue(self._hover_glow)
        self._anim.setEndValue(1.0)
        self._anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._anim.stop()
        self._anim.setStartValue(self._hover_glow)
        self._anim.setEndValue(0.0)
        self._anim.start()
        super().leaveEvent(event)

    def set_kind(self, kind: str):
        self._kind = kind
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()
        rect = QRectF(2, 2, w - 4, h - 4)
        radius = 10

        is_close = self._kind == self.KIND_CLOSE
        base_color = QColor(theme.STATUS_HIGH) if is_close else QColor(theme.ACCENT)

        # Background fill fades in on hover
        if self._hover_glow > 0.01:
            fill = QColor(base_color)
            fill.setAlphaF(0.22 * self._hover_glow if is_close else 0.14 * self._hover_glow)
            painter.setPen(Qt.NoPen)
            painter.setBrush(fill)
            painter.drawRoundedRect(rect, radius, radius)

            border = QColor(base_color)
            border.setAlphaF(0.5 + 0.5 * self._hover_glow)
            pen = QPen(border)
            pen.setWidthF(1.4)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(rect, radius, radius)

        # Icon color brightens on hover
        icon_color = QColor("#ffffff") if (is_close and self._hover_glow > 0.5) else QColor(theme.TEXT_PRIMARY)
        icon_color = self._lerp_color(QColor(theme.TEXT_SECONDARY), icon_color, self._hover_glow if not is_close else 1.0)
        pen = QPen(icon_color)
        pen.setWidthF(1.8)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)

        cx, cy = w / 2, h / 2
        s = min(w, h) * 0.24  # icon half-size

        if self._kind == self.KIND_MINIMIZE:
            painter.drawLine(int(cx - s), int(cy), int(cx + s), int(cy))
        elif self._kind == self.KIND_MAXIMIZE:
            painter.drawRoundedRect(QRectF(cx - s, cy - s, 2 * s, 2 * s), 2, 2)
        elif self._kind == self.KIND_RESTORE:
            # classic "restore" glyph: a smaller square peeking out from
            # behind a larger, offset square
            back = QRectF(cx - s + s * 0.5, cy - s - s * 0.35, 1.5 * s, 1.5 * s)
            front = QRectF(cx - s - s * 0.35, cy - s + s * 0.35, 1.5 * s, 1.5 * s)
            painter.drawRoundedRect(back, 2, 2)
            painter.setBrush(QColor(theme.BG_PANEL))
            painter.drawRoundedRect(front, 2, 2)
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(front, 2, 2)
        elif self._kind == self.KIND_CLOSE:
            painter.drawLine(int(cx - s), int(cy - s), int(cx + s), int(cy + s))
            painter.drawLine(int(cx - s), int(cy + s), int(cx + s), int(cy - s))

        painter.end()

    @staticmethod
    def _lerp_color(c1: QColor, c2: QColor, t: float) -> QColor:
        t = max(0.0, min(1.0, t))
        return QColor(
            int(c1.red() + (c2.red() - c1.red()) * t),
            int(c1.green() + (c2.green() - c1.green()) * t),
            int(c1.blue() + (c2.blue() - c1.blue()) * t),
        )
