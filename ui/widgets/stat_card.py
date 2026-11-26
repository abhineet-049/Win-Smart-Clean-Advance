"""
ui/widgets/stat_card.py
=======================
Compact stat card: icon, uppercase label, big value, optional caption/action.
Used for rows like "SYSTEM OVERVIEW" (Windows / Processor / Memory ...) and
the 4-stat rows on Quick Clean / Privacy / Browsers.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QWidget


class StatCard(QFrame):
    def __init__(
        self,
        icon: str,
        label: str,
        value: str,
        caption: str = "",
        button_text: str = "",
        parent=None,
        gauge_widget: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setFixedWidth(190)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)

        top = QHBoxLayout()
        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 18px;")
        top.addWidget(icon_label)
        top.addStretch(1)
        layout.addLayout(top)

        label_widget = QLabel(label.upper())
        label_widget.setObjectName("StatLabel")
        layout.addWidget(label_widget)

        if gauge_widget is not None:
            layout.addWidget(gauge_widget, 0, Qt.AlignHCenter)
        else:
            value_widget = QLabel(value)
            value_widget.setObjectName("StatValue")
            layout.addWidget(value_widget)
            self.value_label = value_widget

        if caption:
            caption_widget = QLabel(caption)
            caption_widget.setObjectName("StatCaption")
            caption_widget.setWordWrap(True)
            layout.addWidget(caption_widget)

        if button_text:
            btn = QPushButton(button_text)
            btn.setObjectName("SecondaryButton")
            layout.addWidget(btn)
            self.action_button = btn

    def set_value(self, value: str):
        if hasattr(self, "value_label"):
            self.value_label.setText(value)
