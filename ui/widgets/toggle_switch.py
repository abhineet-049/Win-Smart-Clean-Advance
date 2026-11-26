"""
ui/widgets/toggle_switch.py
===========================
Custom-painted pill-shaped toggle switch with a sliding circular knob,
implemented as a QCheckBox subclass with an overridden paintEvent (Qt has
no built-in toggle-switch control).
"""

from PySide6.QtCore import Qt, QRectF, QPropertyAnimation, QEasingCurve, Property
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import QCheckBox

from ui import theme


class ToggleSwitch(QCheckBox):
    def __init__(self, parent=None, checked: bool = False):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(46, 24)
        self._knob_pos = 3.0
        self.setChecked(checked)
        self.stateChanged.connect(self._animate)
        self._anim = QPropertyAnimation(self, b"knob_pos", self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.InOutCubic)
        self._knob_pos = 25.0 if checked else 3.0

    # Animated property -------------------------------------------------
    def _get_knob_pos(self):
        return self._knob_pos

    def _set_knob_pos(self, pos):
        self._knob_pos = pos
        self.update()

    knob_pos = Property(float, _get_knob_pos, _set_knob_pos)

    def _animate(self, state):
        self._anim.stop()
        self._anim.setStartValue(self._knob_pos)
        self._anim.setEndValue(25.0 if state else 3.0)
        self._anim.start()

    # Painting ------------------------------------------------------------
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(0, 0, self.width(), self.height())
        on = self.isChecked()

        track_color = QColor(theme.ACCENT_DIM) if on else QColor(theme.BORDER)
        painter.setPen(Qt.NoPen)
        painter.setBrush(track_color)
        painter.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)

        if on:
            pen = QPen(QColor(theme.ACCENT))
            pen.setWidth(1)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), rect.height() / 2, rect.height() / 2)

        knob_d = rect.height() - 6
        knob_rect = QRectF(self._knob_pos, 3, knob_d, knob_d)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(theme.ACCENT_BRIGHT) if on else QColor(theme.TEXT_SECONDARY))
        painter.drawEllipse(knob_rect)

        painter.end()

    def hitButton(self, pos):
        return self.rect().contains(pos)
