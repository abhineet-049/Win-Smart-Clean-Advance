"""
ui/widgets/icon_ring.py
=========================
Concentric-ring icon badge used by the dialog headers (lock icon for
password dialogs, checkmark icon for the task-complete dialog) — the
same repeated "glowing ringed icon" motif from all three reference
screenshots, built once and reused.
"""

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QFont
from PySide6.QtWidgets import QWidget

from ui import theme


class IconRing(QWidget):
    def __init__(self, glyph: str = "🔒", color: str = theme.ACCENT, size: int = 110, parent=None):
        super().__init__(parent)
        self._glyph = glyph
        self._color = color
        self.setFixedSize(size, size)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(self.width() / 2, self.height() / 2)

        color = QColor(self._color)
        r = min(self.width(), self.height()) / 2 - 4

        for i, (radius_ratio, alpha, width) in enumerate([(1.0, 60, 1.4), (0.82, 120, 1.6), (0.62, 220, 2.2)]):
            c = QColor(color)
            c.setAlpha(alpha)
            pen = QPen(c)
            pen.setWidthF(width)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            rr = r * radius_ratio
            painter.drawEllipse(QRectF(-rr, -rr, rr * 2, rr * 2))

        # small tick marks around the outer ring
        tick_pen = QPen(color)
        tick_pen.setWidthF(1.4)
        painter.setPen(tick_pen)
        for angle in range(0, 360, 45):
            painter.save()
            painter.rotate(angle)
            painter.drawLine(0, int(-r * 1.02), 0, int(-r * 0.9))
            painter.restore()

        painter.setPen(QColor(color))
        f = QFont()
        f.setPointSizeF(r * 0.62)
        painter.setFont(f)
        glyph_rect = QRectF(-r, -r, r * 2, r * 2)
        painter.drawText(glyph_rect, Qt.AlignCenter, self._glyph)

        painter.end()
