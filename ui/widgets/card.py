"""
ui/widgets/card.py
==================
Reusable dark panel with thin cyan-tinted border, small corner radius,
and an uppercase section header with a divider — the base visual unit
used across every page.
"""

from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel, QHBoxLayout, QWidget


class Card(QFrame):
    def __init__(self, title: str = "", parent=None, title_icon: str = ""):
        super().__init__(parent)
        self.setObjectName("Card")
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(16, 14, 16, 16)
        self._layout.setSpacing(10)

        if title:
            header = QHBoxLayout()
            header.setSpacing(8)
            label_text = f"{title_icon}  {title}" if title_icon else title
            title_label = QLabel(label_text.upper())
            title_label.setObjectName("CardTitle")
            header.addWidget(title_label)
            header.addStretch(1)
            self._layout.addLayout(header)

            divider = QFrame()
            divider.setObjectName("CardDivider")
            divider.setFrameShape(QFrame.HLine)
            self._layout.addWidget(divider)

        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(8)
        self._layout.addWidget(self.body)

    def add_widget(self, widget):
        self.body_layout.addWidget(widget)

    def add_layout(self, layout):
        self.body_layout.addLayout(layout)
