"""
ui/widgets/action_table.py
===========================
Table used on Maintenance / Storage / Network pages: Items, Description,
Risk Level badge, a real clickable QPushButton action per row (RUN NOW /
MANAGE / VIEW NOW / CONFIGURE / ANALYZE / TROUBLESHOOT / etc, placed with
setCellWidget — never styled static text), and a Select checkbox.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QWidget,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QAbstractItemView,
)

from ui.widgets.risk_badge import RiskBadge
from ui.widgets.cyber_checkbox import CyberCheckBox


class ActionTable(QTableWidget):
    """rows: list of dicts with keys: icon, name, desc, risk, action_label, checked(optional)
    action_triggered(row_index, action_label) is emitted when a row's button is clicked.
    """

    action_triggered = Signal(int, str)
    selection_changed = Signal()

    def __init__(self, rows: list[dict], parent=None):
        super().__init__(parent)
        self.setColumnCount(5)
        self.setHorizontalHeaderLabels(["ITEMS", "DESCRIPTION", "RISK LEVEL", "ACTION", "SELECT"])
        self.verticalHeader().setVisible(False)
        self.setShowGrid(False)
        self.setSelectionMode(QAbstractItemView.NoSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setFocusPolicy(Qt.NoFocus)

        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        for col in (2, 3, 4):
            header.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        self.verticalHeader().setDefaultSectionSize(50)

        self._checkboxes: list[QCheckBox] = []
        self.set_rows(rows)

    def set_rows(self, rows: list[dict]):
        self.setRowCount(len(rows))
        self._checkboxes = []
        for r, row in enumerate(rows):
            name_cell = QWidget()
            h = QHBoxLayout(name_cell)
            h.setContentsMargins(8, 4, 4, 4)
            h.setSpacing(8)
            icon_label = QLabel(row.get("icon", "•"))
            icon_label.setStyleSheet("font-size: 15px;")
            icon_label.setFixedWidth(20)
            h.addWidget(icon_label)
            name_label = QLabel(row["name"])
            name_label.setStyleSheet("color: #e7f6fb; font-size: 12px; font-weight: 600;")
            h.addWidget(name_label, 1)
            self.setCellWidget(r, 0, name_cell)

            desc_item = QTableWidgetItem(row.get("desc", ""))
            desc_item.setForeground(QColor("#7b93a3"))
            self.setItem(r, 1, desc_item)

            self.setCellWidget(r, 2, RiskBadge(row.get("risk", "LOW")))

            btn = QPushButton(row.get("action_label", "RUN NOW"))
            btn.setObjectName("RowActionButton")
            btn.clicked.connect(lambda _checked=False, i=r, lbl=row.get("action_label", ""): self.action_triggered.emit(i, lbl))
            self.setCellWidget(r, 3, btn)

            cb_container = QWidget()
            cb_layout = QHBoxLayout(cb_container)
            cb_layout.setContentsMargins(0, 0, 0, 0)
            cb_layout.setAlignment(Qt.AlignCenter)
            cb = CyberCheckBox(checked=row.get("checked", False))
            cb.stateChanged.connect(lambda _s: self.selection_changed.emit())
            cb_layout.addWidget(cb)
            self.setCellWidget(r, 4, cb_container)
            self._checkboxes.append(cb)

        self.selection_changed.emit()

    def set_all_checked(self, checked: bool):
        for cb in self._checkboxes:
            cb.setChecked(checked)

    def checked_rows(self) -> list[int]:
        return [i for i, cb in enumerate(self._checkboxes) if cb.isChecked()]

    def checked_count(self) -> int:
        return sum(1 for cb in self._checkboxes if cb.isChecked())
