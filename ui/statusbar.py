"""
ui/statusbar.py
================
Thin segmented bottom status bar, persistent across all pages:
OS icon + Windows version/build · shield icon + Administrator/Full Access
(green) · Current Task + animated Progress % + elapsed/remaining time ·
Space Recovered value · circular status icon + READY/Idle (or
SCANNING/CLEANING while active).

Problem 3 in the build brief asked for real progress indicators during
scan/clean: percentage completion, current task, elapsed time, and
remaining time — all four are implemented here, wired from
ui/pages/base_page.py's scan/clean progress callbacks.
"""

import time

from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, Property
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QProgressBar, QFrame

from ui import theme
from services import system_info


class _AnimatedProgressBar(QProgressBar):
    """A QProgressBar whose value eases toward each new target instead of
    jumping instantly — the "professional animated progress bar" ask."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._display_value = 0.0
        self._anim = QPropertyAnimation(self, b"display_value", self)
        self._anim.setDuration(220)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def _get_display_value(self):
        return self._display_value

    def _set_display_value(self, value):
        self._display_value = value
        super().setValue(int(value))

    display_value = Property(float, _get_display_value, _set_display_value)

    def animate_to(self, target: int):
        self._anim.stop()
        self._anim.setStartValue(self._display_value)
        self._anim.setEndValue(float(target))
        self._anim.start()


class StatusBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("StatusBar")
        self.setFixedHeight(theme.STATUSBAR_HEIGHT)
        self._task_start_time: float | None = None

        root = QHBoxLayout(self)
        root.setContentsMargins(16, 4, 16, 4)
        root.setSpacing(0)

        edition, bitness, build = system_info.get_windows_edition()

        self.os_label = self._segment(
            "🪟", f"{edition}\n{bitness} · Build {build}", theme.TEXT_PRIMARY
        )
        root.addWidget(self.os_label)
        root.addWidget(self._divider())

        admin = system_info.is_admin()
        self.admin_label = self._segment(
            "🛡", "Administrator\n" + ("Full Access" if admin else "Limited Access"),
            theme.STATUS_SUCCESS if admin else theme.STATUS_MEDIUM,
        )
        root.addWidget(self.admin_label)
        root.addWidget(self._divider())

        # ---- Progress block: current task + animated bar + times ----
        progress_box = QVBoxLayout()
        progress_box.setSpacing(2)

        cap_row = QHBoxLayout()
        self.task_label = QLabel("Progress")
        self.task_label.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 10px;")
        cap_row.addWidget(self.task_label)
        cap_row.addStretch(1)
        self.progress_percent = QLabel("0%")
        self.progress_percent.setStyleSheet(f"color: {theme.TEXT_PRIMARY}; font-size: 13px; font-weight: 700;")
        cap_row.addWidget(self.progress_percent)
        progress_box.addLayout(cap_row)

        self.progress_bar = _AnimatedProgressBar()
        self.progress_bar.setFixedWidth(200)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setValue(0)
        progress_box.addWidget(self.progress_bar)

        time_row = QHBoxLayout()
        self.elapsed_label = QLabel("Elapsed: 00:00")
        self.elapsed_label.setStyleSheet(f"color: {theme.TEXT_MUTED}; font-size: 9px;")
        time_row.addWidget(self.elapsed_label)
        time_row.addStretch(1)
        self.remaining_label = QLabel("Remaining: —")
        self.remaining_label.setStyleSheet(f"color: {theme.TEXT_MUTED}; font-size: 9px;")
        time_row.addWidget(self.remaining_label)
        progress_box.addLayout(time_row)

        progress_widget = QWidget()
        progress_widget.setLayout(progress_box)
        root.addWidget(progress_widget)
        root.addWidget(self._divider())

        space_box = QVBoxLayout()
        space_box.setSpacing(2)
        space_caption = QLabel("Space Recovered")
        space_caption.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 10px;")
        self.space_value = QLabel("0 Bytes")
        self.space_value.setStyleSheet(f"color: {theme.STATUS_SUCCESS}; font-size: 13px; font-weight: 700;")
        space_box.addWidget(space_caption)
        space_box.addWidget(self.space_value)
        space_widget = QWidget()
        space_widget.setLayout(space_box)
        root.addWidget(space_widget)
        root.addWidget(self._divider())

        status_box = QHBoxLayout()
        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet(f"color: {theme.STATUS_SUCCESS}; font-size: 13px;")
        status_box.addWidget(self.status_dot)
        status_text_box = QVBoxLayout()
        status_text_box.setSpacing(0)
        self.status_title = QLabel("READY")
        self.status_title.setStyleSheet(f"color: {theme.TEXT_PRIMARY}; font-size: 13px; font-weight: 700;")
        self.status_caption = QLabel("Idle")
        self.status_caption.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 10px;")
        status_text_box.addWidget(self.status_title)
        status_text_box.addWidget(self.status_caption)
        status_box.addLayout(status_text_box)
        status_widget = QWidget()
        status_widget.setLayout(status_box)
        root.addWidget(status_widget)

    @staticmethod
    def _divider() -> QFrame:
        f = QFrame()
        f.setFrameShape(QFrame.VLine)
        f.setStyleSheet(f"color: {theme.BORDER}; margin: 0 16px;")
        return f

    @staticmethod
    def _segment(icon: str, text: str, color: str) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 16px;")
        h.addWidget(icon_label)
        text_label = QLabel(text)
        text_label.setStyleSheet(f"color: {color}; font-size: 11px; font-weight: 600;")
        h.addWidget(text_label)
        return w

    # ------------------------------------------------------------------
    def start_task_timer(self):
        """Call when a scan/clean operation begins — resets the elapsed
        clock used to compute both Elapsed and estimated Remaining time."""
        self._task_start_time = time.time()
        self.elapsed_label.setText("Elapsed: 00:00")
        self.remaining_label.setText("Remaining: —")

    def set_progress(self, percent: int, current_task: str | None = None):
        percent = max(0, min(100, percent))
        self.progress_bar.animate_to(percent)
        self.progress_percent.setText(f"{percent}%")
        if current_task:
            self.task_label.setText(current_task)

        if self._task_start_time is not None:
            elapsed = time.time() - self._task_start_time
            self.elapsed_label.setText(f"Elapsed: {self._format_time(elapsed)}")
            if percent > 0:
                total_estimate = elapsed / (percent / 100.0)
                remaining = max(0.0, total_estimate - elapsed)
                self.remaining_label.setText(f"Remaining: ~{self._format_time(remaining)}")
            else:
                self.remaining_label.setText("Remaining: calculating…")

    def finish_task_timer(self):
        self._task_start_time = None
        self.remaining_label.setText("Remaining: —")
        self.task_label.setText("Progress")

    def set_space_recovered(self, text: str):
        self.space_value.setText(text)

    def set_status(self, title: str, caption: str, color: str = None):
        self.status_title.setText(title)
        self.status_caption.setText(caption)
        self.status_dot.setStyleSheet(f"color: {color or theme.STATUS_SUCCESS}; font-size: 13px;")

    @staticmethod
    def _format_time(seconds: float) -> str:
        seconds = max(0, int(seconds))
        return f"{seconds // 60:02d}:{seconds % 60:02d}"
