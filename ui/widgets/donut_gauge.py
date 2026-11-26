"""
ui/widgets/donut_gauge.py
=========================
Single reusable QPainter-based ring/donut gauge widget.

Reused for:
  - Dashboard: Memory/Disk/Free-space rings, Recoverable Space centerpiece
  - Quick Clean: Quick Clean Profile gauge, Space Recovery Breakdown donut
  - Advanced Clean: Category Details donut
  - Privacy: Privacy Overview color-wheel donut
  - Browsers: Space Recovery donut
  - Storage: Storage usage ring

Deliberately NOT built on QtCharts, since QtCharts cannot produce the thin
glowing single-stroke ring with centered text seen in the reference design.
"""

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QFont
from PySide6.QtWidgets import QWidget

from ui import theme


class DonutGauge(QWidget):
    """A thin glowing ring gauge.

    Two modes:
      * Single percentage mode: pass `value` (0-100) -> one accent arc + a
        dim track arc for the remainder.
      * Multi-segment mode: pass `segments` = [(label, value, color), ...]
        drawn back to back around the ring (used for category breakdown
        donuts such as "Recoverable Space" / "Category Details").

    `center_text` is the large bold value drawn in the middle (e.g. "42%"
    or "8.74 GB"), `center_subtext` is the small caption line beneath it.
    """

    def __init__(
        self,
        value: float | None = None,
        segments: list[tuple[str, float, str]] | None = None,
        center_text: str = "",
        center_subtext: str = "",
        ring_width: float = 10.0,
        accent: str = theme.ACCENT,
        parent=None,
    ):
        super().__init__(parent)
        self._value = value
        self._segments = segments or []
        self._center_text = center_text
        self._center_subtext = center_subtext
        self._ring_width = ring_width
        self._accent = accent
        self.setMinimumSize(120, 120)

    # ------------------------------------------------------------------
    def set_value(self, value: float, center_text: str | None = None):
        self._value = value
        if center_text is not None:
            self._center_text = center_text
        self.update()

    def set_segments(self, segments: list[tuple[str, float, str]], center_text: str | None = None):
        self._segments = segments
        if center_text is not None:
            self._center_text = center_text
        self.update()

    def set_center(self, text: str, subtext: str | None = None):
        self._center_text = text
        if subtext is not None:
            self._center_subtext = subtext
        self.update()

    # ------------------------------------------------------------------
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        side = min(self.width(), self.height())
        margin = self._ring_width / 2 + 4
        rect = QRectF(
            (self.width() - side) / 2 + margin,
            (self.height() - side) / 2 + margin,
            side - 2 * margin,
            side - 2 * margin,
        )

        # Background track
        track_pen = QPen(QColor(theme.BORDER))
        track_pen.setWidth(int(self._ring_width))
        track_pen.setCapStyle(Qt.RoundCap)
        painter.setPen(track_pen)
        painter.drawArc(rect, 0, 360 * 16)

        start_angle = 90 * 16  # 12 o'clock, Qt angles are counter-clockwise

        if self._segments:
            total = sum(v for _, v, _ in self._segments) or 1
            angle_acc = 0.0
            for _label, value, color in self._segments:
                span = (value / total) * 360.0
                pen = QPen(QColor(color))
                pen.setWidth(int(self._ring_width))
                pen.setCapStyle(Qt.RoundCap)
                painter.setPen(pen)
                painter.drawArc(rect, int(start_angle - angle_acc * 16), int(-span * 16))
                angle_acc += span
        elif self._value is not None:
            span = max(0.0, min(100.0, self._value)) / 100.0 * 360.0
            pen = QPen(QColor(self._accent))
            pen.setWidth(int(self._ring_width))
            pen.setCapStyle(Qt.RoundCap)
            painter.setPen(pen)
            painter.drawArc(rect, start_angle, int(-span * 16))

        # Center text
        if self._center_text:
            painter.setPen(QColor(theme.TEXT_PRIMARY))
            f = QFont()
            f.setBold(True)
            f.setPointSizeF(max(10.0, side * 0.16))
            painter.setFont(f)
            text_rect = QRectF(rect.x(), rect.y(), rect.width(), rect.height() * 0.55)
            painter.drawText(rect, Qt.AlignCenter, self._center_text)

        if self._center_subtext:
            painter.setPen(QColor(theme.TEXT_SECONDARY))
            f2 = QFont()
            f2.setPointSizeF(max(7.0, side * 0.06))
            painter.setFont(f2)
            sub_rect = QRectF(rect.x(), rect.y() + rect.height() * 0.62, rect.width(), rect.height() * 0.2)
            painter.drawText(sub_rect, Qt.AlignCenter, self._center_subtext)

        painter.end()
