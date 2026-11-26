"""
ui/widgets/system_info_card.py
=================================
Wide info card for text-heavy system details (Windows edition, full
processor name) — deliberately NOT the square StatCard, since cramming a
full processor name like "12th Gen Intel(R) Core(TM) i5-12500 (3.00 GHz)"
into a narrow square card is exactly what caused the truncation in
Problem 3. This card wraps text properly and sizes to its content instead
of clipping.
"""

from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QLabel

from ui import theme


class SystemInfoCard(QFrame):
    def __init__(self, icon: str, title: str, lines: list[str], parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setMinimumWidth(260)
        self.setMaximumWidth(420)

        root = QHBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(14)

        icon_label = QLabel(icon)
        icon_label.setStyleSheet(f"font-size: 28px; color: {theme.ACCENT};")
        icon_label.setFixedWidth(40)
        root.addWidget(icon_label)

        text_box = QVBoxLayout()
        text_box.setSpacing(4)

        title_label = QLabel(title.upper())
        title_label.setObjectName("StatLabel")
        text_box.addWidget(title_label)

        self._value_labels = []
        for i, line in enumerate(lines):
            l = QLabel(line)
            l.setWordWrap(True)
            if i == 0:
                l.setStyleSheet(f"color: {theme.TEXT_PRIMARY}; font-size: 14px; font-weight: 700;")
            else:
                l.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 11px;")
            text_box.addWidget(l)
            self._value_labels.append(l)

        root.addLayout(text_box, 1)

    def set_lines(self, lines: list[str]):
        for label, text in zip(self._value_labels, lines):
            label.setText(text)
