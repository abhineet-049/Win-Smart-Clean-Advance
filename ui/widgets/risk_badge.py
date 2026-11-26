"""
ui/widgets/risk_badge.py
========================
Small colored-dot + text badge used inside table cells to show risk level
(LOW / MEDIUM / HIGH). Built as a lightweight QWidget so it can be dropped
into a QTableWidget cell via setCellWidget(), or via the delegate in
items_table.py.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel

from ui import theme


class RiskBadge(QWidget):
    def __init__(self, level: str, parent=None):
        super().__init__(parent)
        self.level = (level or "LOW").upper()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(6)

        color = theme.risk_color(self.level)
        dot = QLabel("●")
        dot.setStyleSheet(f"color: {color}; font-size: 12px;")
        layout.addWidget(dot)

        text = QLabel(self.level)
        text.setStyleSheet(f"color: {color}; font-size: 12px; font-weight: 700; letter-spacing: 0.5px;")
        layout.addWidget(text)
        layout.addStretch(1)
        self.setLayout(layout)
