"""
ui/dialogs/task_complete_dialog.py
====================================
Generic "task completed" celebration dialog, adapted from the reference
"Benchmark Test Completed" screenshot: glowing checkmark ring, title,
message, two stat boxes, a primary "View Report" action and a "Close"
button. Reused for both Scan-completed and Clean-completed moments.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QPushButton, QHBoxLayout, QVBoxLayout, QFrame

from ui import theme
from ui.dialogs.cyber_dialog import CyberDialog
from ui.widgets.icon_ring import IconRing


class TaskCompleteDialog(CyberDialog):
    def __init__(
        self,
        title: str = "TASK COMPLETED",
        message: str = "The requested task finished successfully.",
        stat1_label: str = "Total Time",
        stat1_value: str = "00:00",
        stat2_label: str = "Items Processed",
        stat2_value: str = "0",
        on_view_report=None,
        parent=None,
    ):
        super().__init__(parent, width=460)
        self._on_view_report = on_view_report

        header = QVBoxLayout()
        header.setAlignment(Qt.AlignHCenter)
        header.addWidget(IconRing("✓", theme.STATUS_SUCCESS, 96), 0, Qt.AlignHCenter)

        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet(f"color: {theme.STATUS_SUCCESS}; font-size: 20px; font-weight: 800; letter-spacing: 1px;")
        header.addWidget(title_label)
        self.content_layout.addLayout(header)

        rule = QFrame()
        rule.setFixedHeight(1)
        rule.setStyleSheet(f"background: {theme.BORDER};")
        self.content_layout.addWidget(rule)

        msg = QLabel(message)
        msg.setWordWrap(True)
        msg.setAlignment(Qt.AlignCenter)
        msg.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 12px;")
        self.content_layout.addWidget(msg)

        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)
        stats_row.addWidget(self._stat_box("⏱", stat1_label, stat1_value))
        stats_row.addWidget(self._stat_box("📊", stat2_label, stat2_value))
        self.content_layout.addLayout(stats_row)

        if on_view_report:
            view_btn = QPushButton("VIEW REPORT")
            view_btn.setObjectName("PrimaryButton")
            view_btn.setMinimumHeight(42)
            view_btn.clicked.connect(self._view_report)
            self.content_layout.addWidget(view_btn)

        close_btn = QPushButton("CLOSE")
        close_btn.setObjectName("SecondaryButton")
        close_btn.setMinimumHeight(38)
        close_btn.clicked.connect(self.accept)
        self.content_layout.addWidget(close_btn)

    def _view_report(self):
        if self._on_view_report:
            self._on_view_report()
        self.accept()

    @staticmethod
    def _stat_box(icon: str, label: str, value: str) -> QFrame:
        box = QFrame()
        box.setObjectName("Card")
        v = QVBoxLayout(box)
        v.setContentsMargins(14, 10, 14, 10)
        v.setSpacing(2)
        top = QHBoxLayout()
        icon_label = QLabel(icon)
        icon_label.setStyleSheet(f"color: {theme.ACCENT}; font-size: 15px;")
        top.addWidget(icon_label)
        label_widget = QLabel(label)
        label_widget.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 11px;")
        top.addWidget(label_widget)
        top.addStretch(1)
        v.addLayout(top)
        value_label = QLabel(value)
        value_label.setStyleSheet(f"color: {theme.ACCENT}; font-size: 18px; font-weight: 800;")
        v.addWidget(value_label)
        return box
