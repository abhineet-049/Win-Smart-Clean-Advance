"""
ui/widgets/items_table.py
==========================
Reusable "items to clean" data table: QTableWidget with a rich first column
(icon + name + description), Files, Size, a colored Risk-Level badge column,
a Recommendation/Description column, and a checkbox Select column.

Risk-aware defaults are honored here: LOW risk rows are checked by default;
MEDIUM/HIGH rows start unchecked and require explicit user selection.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QAbstractItemView,
)

from ui.widgets.risk_badge import RiskBadge
from ui.widgets.cyber_checkbox import CyberCheckBox


class ItemsTable(QTableWidget):
    """rows: list of dicts with keys:
        icon, name, desc, files, size, risk, note, checked(optional)
    """

    selection_changed = Signal()

    def __init__(self, rows: list[dict], note_header: str = "RECOMMENDATION", parent=None):
        super().__init__(parent)
        self._note_header = note_header
        self.setColumnCount(6)
        self.setHorizontalHeaderLabels(["ITEM", "FILES", "SIZE", "RISK LEVEL", note_header, "SELECT"])
        self.verticalHeader().setVisible(False)
        self.setShowGrid(False)
        self.setSelectionMode(QAbstractItemView.NoSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setFocusPolicy(Qt.NoFocus)

        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for col in (1, 2, 3, 4, 5):
            header.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        self.verticalHeader().setDefaultSectionSize(52)

        self._checkboxes: list[QCheckBox] = []
        self.set_rows(rows)

    # ------------------------------------------------------------------
    def set_rows(self, rows: list[dict]):
        self.setRowCount(len(rows))
        self._checkboxes = []
        for r, row in enumerate(rows):
            self.setCellWidget(r, 0, self._make_item_cell(row["icon"], row["name"], row["desc"]))

            files_item = QTableWidgetItem(str(row.get("files", "—")))
            files_item.setTextAlignment(Qt.AlignCenter)
            self.setItem(r, 1, files_item)

            size_item = QTableWidgetItem(str(row.get("size", "—")))
            size_item.setTextAlignment(Qt.AlignCenter)
            self.setItem(r, 2, size_item)

            risk = row.get("risk", "LOW")
            self.setCellWidget(r, 3, RiskBadge(risk))

            note_item = QTableWidgetItem(str(row.get("note", "")))
            self.setItem(r, 4, note_item)

            default_checked = row.get("checked", False)
            cb_container = QWidget()
            cb_layout = QHBoxLayout(cb_container)
            cb_layout.setContentsMargins(0, 0, 0, 0)
            cb_layout.setAlignment(Qt.AlignCenter)
            cb = CyberCheckBox(checked=default_checked)
            cb.stateChanged.connect(lambda _s: self.selection_changed.emit())
            cb_layout.addWidget(cb)
            self.setCellWidget(r, 5, cb_container)
            self._checkboxes.append(cb)

        self.selection_changed.emit()

    @staticmethod
    def _make_item_cell(icon: str, name: str, desc: str) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(8, 4, 4, 4)
        h.setSpacing(10)
        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 16px;")
        icon_label.setFixedWidth(24)
        h.addWidget(icon_label)

        v = QVBoxLayout()
        v.setSpacing(1)
        name_label = QLabel(name)
        name_label.setStyleSheet("color: #e7f6fb; font-size: 13px; font-weight: 600;")
        desc_label = QLabel(desc)
        desc_label.setStyleSheet("color: #7b93a3; font-size: 11px;")
        v.addWidget(name_label)
        v.addWidget(desc_label)
        h.addLayout(v, 1)
        return w

    # ------------------------------------------------------------------
    def set_all_checked(self, checked: bool):
        for cb in self._checkboxes:
            cb.setChecked(checked)

    def checked_rows(self) -> list[int]:
        return [i for i, cb in enumerate(self._checkboxes) if cb.isChecked()]

    def checked_count(self) -> int:
        return sum(1 for cb in self._checkboxes if cb.isChecked())
