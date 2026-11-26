"""
ui/widgets/cyber_checkbox.py
=============================
Custom-painted checkbox used EVERYWHERE a "Select" checkbox appears
(items/action tables, options panels, scheduler category picker).

Qt's stock QCheckBox indicator, once given a solid `background:` color via
QSS for the :checked state, renders as a flat filled square with no
checkmark glyph at all -- which is exactly the "solid color, no checkmark"
complaint. This subclass takes over painting completely: unchecked state
is an empty dark box with a dim border; checked state brightens the
border, tints the fill, and draws an actual check-tick glyph, matching
the reference screenshot.

Supports an optional inline text label (drawn to the right of the box) so
it can also stand in for QCheckBox(text) call sites such as Scheduler's
per-category checkboxes, not just bare "Select" column checkboxes.
"""

from PySide6.QtCore import Qt, QRectF, QPointF, QSize
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import QCheckBox

from ui import theme


class CyberCheckBox(QCheckBox):
    def __init__(self, text: str = "", parent=None, box_size: int = 18, checked: bool = False):
        super().__init__(text, parent)
        self._box = box_size
        self.setCursor(Qt.PointingHandCursor)
        self.setChecked(checked)
        if not text:
            self.setFixedSize(box_size + 6, box_size + 6)

    def sizeHint(self) -> QSize:
        s = self._box
        w = s + 6
        h = s + 6
        text = self.text()
        if text:
            fm = self.fontMetrics()
            w += 8 + fm.horizontalAdvance(text)
            h = max(h, fm.height() + 6)
        return QSize(w, h)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        s = self._box
        margin = 3.0
        rect = QRectF(margin, (self.height() - s) / 2.0, s, s)
        checked = self.isChecked()
        radius = max(3.0, s * 0.22)

        border_color = QColor(theme.ACCENT) if checked else QColor(theme.BORDER_BRIGHT)
        fill_color = QColor(theme.ACCENT)
        fill_color.setAlphaF(0.16 if checked else 0.0)

        pen = QPen(border_color)
        pen.setWidthF(1.6)
        painter.setPen(pen)
        painter.setBrush(fill_color if checked else QColor(theme.BG_INPUT))
        painter.drawRoundedRect(rect, radius, radius)

        if checked:
            tick_pen = QPen(QColor(theme.ACCENT_BRIGHT))
            tick_pen.setWidthF(max(1.8, s * 0.11))
            tick_pen.setCapStyle(Qt.RoundCap)
            tick_pen.setJoinStyle(Qt.RoundJoin)
            painter.setPen(tick_pen)
            x0, y0 = rect.x(), rect.y()
            p1 = QPointF(x0 + s * 0.22, y0 + s * 0.54)
            p2 = QPointF(x0 + s * 0.42, y0 + s * 0.74)
            p3 = QPointF(x0 + s * 0.80, y0 + s * 0.28)
            painter.drawLine(p1, p2)
            painter.drawLine(p2, p3)

        text = self.text()
        if text:
            painter.setPen(QColor(theme.TEXT_SECONDARY))
            text_rect = QRectF(rect.right() + 8, 0, self.width() - rect.right() - 8, self.height())
            painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, text)

        painter.end()

    def hitButton(self, pos):
        return self.rect().contains(pos)
