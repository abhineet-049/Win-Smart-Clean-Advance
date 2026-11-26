"""
ui/widgets/category_chip.py
============================
Small icon + label + size chip used in the Dashboard "CLEANING CATEGORIES"
grid (Temp Files, System Cache, User Cache, Log Files, Dumps, ...).
"""

from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QLabel


class CategoryChip(QFrame):
    def __init__(self, icon: str, label: str, size: str, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        h = QHBoxLayout(self)
        h.setContentsMargins(12, 10, 12, 10)
        h.setSpacing(10)

        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 18px;")
        h.addWidget(icon_label)

        v = QVBoxLayout()
        v.setSpacing(2)
        name_label = QLabel(label.upper())
        name_label.setStyleSheet("color: #b9cbd6; font-size: 11px; font-weight: 700; letter-spacing: 0.5px;")
        size_label = QLabel(size)
        size_label.setStyleSheet("color: #ffffff; font-size: 14px; font-weight: 700;")
        v.addWidget(name_label)
        v.addWidget(size_label)
        h.addLayout(v, 1)
