"""
ui/pages/storage.py
=====================
Storage — CLEANING-ONLY tasks. Informational/troubleshooting tools that
were previously here (Volume Information, Power Plan Manager, Temporary
Files Viewer, Large File Finder) have been removed per Problem 2 in the
build brief ("only cleaning related task not troubleshooting related
task"). DISM Component Store Cleanup is also removed from here since it's
identical to Maintenance's "Component Cleanup" — kept in Maintenance only
to avoid duplication. Enable/Disable Hibernation are configuration
toggles, not cleaning, so they've moved out too; only the actual
space-recovery action (removing hiberfil.sys) stays.
"""

import platform
import subprocess

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QMessageBox

from ui import theme
from ui.pages.base_page import BasePage
from ui.widgets.card import Card
from ui.widgets.donut_gauge import DonutGauge
from services import system_info

IS_WINDOWS = platform.system() == "Windows"


def _run_or_report(parent, title: str, cmd: list[str]):
    if not IS_WINDOWS:
        QMessageBox.information(parent, title, f"{title} requires Windows.\nCommand: {' '.join(cmd)}")
        return
    try:
        subprocess.Popen(cmd)
        QMessageBox.information(parent, title, f"{title} started.")
    except Exception as exc:
        QMessageBox.warning(parent, title, f"Could not start {title}: {exc}")


class StoragePage(BasePage):
    def __init__(self, parent=None, status_bar=None):
        super().__init__(parent, status_bar=status_bar)
        self.build_header("🗄", "Storage", "Free up disk space with cleaning-focused storage tools.")

        rows = [
            dict(key="disk_cleanup", icon="🧹", name="Disk Cleanup", desc="Run the Windows Disk Cleanup utility.",
                 risk="LOW", action_label="RUN NOW",
                 handler=lambda: _run_or_report(self, "Disk Cleanup", ["cleanmgr.exe"])),
            dict(key="storage_sense", icon="🗄", name="Storage Sense", desc="Run Storage Sense's automatic cleanup now.",
                 risk="LOW", action_label="RUN NOW",
                 handler=lambda: _run_or_report(self, "Storage Sense", ["ms-settings:storagesense"])),
            dict(key="remove_hiberfil", icon="🗑", name="Remove hiberfil.sys", desc="Disables hibernation and permanently removes hiberfil.sys to reclaim space.",
                 risk="MEDIUM", action_label="REMOVE", handler=self._remove_hiberfil),
            dict(key="empty_folders", icon="📂", name="Empty Folder Finder", desc="Finds and removes genuinely empty folders.",
                 risk="LOW", action_label="FIND & CLEAN", handler=self._find_and_clean_empty_folders),
        ]

        from ui.widgets.action_table import ActionTable
        self._action_rows = rows
        self._row_data = [{"name": r["name"], "desc": r["desc"], "risk": r["risk"], "files": "—", "size": "—"} for r in rows]
        self.table = ActionTable(rows)
        self.table.setMinimumHeight(240)
        self.layout_root.addWidget(self.table)

        self.footer_btn = self.build_footer(
            [("Total Items", "4 Items")],
            "RUN SELECTED",
            on_click=self._run_selected,
        )

        self.right_panel_widget = self._build_right_panel()

    def _run_selected(self):
        checked = self.table.checked_rows()
        if not checked:
            QMessageBox.information(self, "Nothing selected", "Please select at least one item to run.")
            return
        for i in checked:
            handler = self._action_rows[i].get("handler")
            if handler:
                handler()

    def _remove_hiberfil(self):
        confirm = QMessageBox.question(
            self, "Remove hiberfil.sys",
            "This disables hibernation and permanently removes hiberfil.sys. "
            "Fast Startup will also stop working until hibernation is re-enabled.\n\nContinue?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            return
        _run_or_report(self, "Remove hiberfil.sys", ["powercfg.exe", "/hibernate", "off"])

    def _find_and_clean_empty_folders(self):
        import os
        root = "C:\\" if IS_WINDOWS else os.path.expanduser("~")
        from services.scanner import is_path_safe
        empties = []
        try:
            for dirpath, dirs, files in os.walk(root, topdown=False):
                if not dirs and not files and is_path_safe(dirpath):
                    empties.append(dirpath)
                if len(empties) >= 200:
                    break
        except Exception:
            pass
        if not empties:
            QMessageBox.information(self, "Empty Folder Finder", "No empty folders found.")
            return
        confirm = QMessageBox.question(
            self, "Confirm Cleanup",
            f"Found {len(empties)} empty folder(s). Remove them?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            return
        removed = 0
        for d in empties:
            try:
                os.rmdir(d)
                removed += 1
            except OSError:
                continue
        QMessageBox.information(self, "Empty Folder Finder", f"Removed {removed} empty folder(s).")

    def _build_right_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        disk = system_info.get_disk_info()
        overview_card = Card("Storage Overview")
        ov = QVBoxLayout()
        ov.setAlignment(Qt.AlignHCenter)
        gauge = DonutGauge(value=disk.percent_used, center_text=f"{disk.percent_used:.0f}%", center_subtext="Used", ring_width=12)
        gauge.setFixedSize(150, 150)
        ov.addWidget(gauge, 0, Qt.AlignHCenter)
        overview_card.add_layout(ov)
        for label, value in (("Used Space", f"{disk.used_gb:.0f} GB"), ("Free Space", f"{disk.free_gb:.0f} GB"), ("Total Space", f"{disk.total_gb:.0f} GB")):
            row = QHBoxLayout()
            row.addWidget(self._label(label))
            row.addStretch(1)
            row.addWidget(self._value(value))
            overview_card.add_layout(row)
        layout.addWidget(overview_card)

        desc_card = Card("Description")
        desc_card.add_widget(self._label(
            "Storage tools here only remove data or reclaim disk space — "
            "informational/diagnostic tools (volume info, power plans, file "
            "viewers) have moved out of this page."
        ))
        layout.addWidget(desc_card)

        layout.addStretch(1)
        return panel

    @staticmethod
    def _label(text: str, color: str = theme.TEXT_SECONDARY) -> QLabel:
        l = QLabel(text)
        l.setWordWrap(True)
        l.setStyleSheet(f"color: {color}; font-size: 11px;")
        return l

    @staticmethod
    def _value(text: str, color: str = theme.TEXT_PRIMARY) -> QLabel:
        l = QLabel(text)
        l.setStyleSheet(f"color: {color}; font-size: 14px; font-weight: 700;")
        return l
