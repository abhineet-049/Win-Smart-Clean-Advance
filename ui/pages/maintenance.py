"""
ui/pages/maintenance.py
=========================
Maintenance — CLEANING-ONLY tasks (troubleshooting/informational tools
like SFC, Startup Manager, Services Manager, Scheduled Tasks, System
Restore, Drivers/System Information viewers have been moved out — SFC and
the info viewers aren't cleaning at all, and Startup/Services/Scheduled
Tasks management now lives on the new Expert Clean page).

Note on de-duplication (Problem 2 in the build brief): the brief's own
Maintenance list included "Store Cache Cleanup" and "Windows Logs Cleanup"
alongside Advanced Clean's "Windows Store Cache" and "Event Logs" — those
are the same underlying operations under different names. Rather than
implement the same action twice in two places (reintroducing exactly the
duplication problem this pass is fixing), both are kept ONLY in Advanced
Clean ("Deep System Cleanup" fits them better), and Maintenance keeps the
three tasks that are genuinely distinct.
"""

import platform
import subprocess

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QMessageBox

from ui import theme
from ui.pages.base_page import BasePage
from ui.widgets.card import Card
from services import scanner as scanner_service
from services import cleaner as cleaner_service
from services import driver_cleanup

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


class MaintenancePage(BasePage):
    def __init__(self, parent=None, status_bar=None):
        super().__init__(parent, status_bar=status_bar)
        self.build_header("🔧", "Maintenance", "Cleaning-focused maintenance tasks that keep your system tidy.")

        rows = [
            dict(key="component_cleanup", icon="📦", name="Component Cleanup",
                 desc="Cleans the Windows component store (WinSxS) of superseded update components.",
                 risk="MEDIUM", action_label="RUN NOW",
                 handler=lambda: _run_or_report(self, "Component Cleanup",
                                                 ["dism.exe", "/Online", "/Cleanup-Image", "/StartComponentCleanup"])),
            dict(key="driver_cleanup", icon="🖴", name="Driver Cleanup",
                 desc="Removes superseded driver packages from the Driver Store — never an in-use driver.",
                 risk="MEDIUM", action_label="SCAN & CLEAN", handler=self._run_driver_cleanup),
            dict(key="temp_install_files", icon="📁", name="Temporary Installation Files",
                 desc="Removes leftover *.tmp / *.msi / *.msp installer files from temp folders.",
                 risk="LOW", action_label="CLEAN NOW", handler=self._run_temp_install_cleanup),
        ]

        from ui.widgets.action_table import ActionTable
        self._action_rows = rows
        self._row_data = [{"name": r["name"], "desc": r["desc"], "risk": r["risk"], "files": "—", "size": "—"} for r in rows]
        self.table = ActionTable(rows)
        self.table.setMinimumHeight(220)
        self.layout_root.addWidget(self.table)

        self.footer_btn = self.build_footer(
            [("Total Items", "3 Items"), ("Estimated Time", "1 - 5 Minutes")],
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

    def _run_driver_cleanup(self):
        superseded = driver_cleanup.find_superseded_drivers()
        if not superseded:
            QMessageBox.information(self, "Driver Cleanup", "No superseded driver packages were found.")
            return
        names = "\n".join(f"  • {p.get('original_name','?')}  ({p.get('date','?')})" for p in superseded[:10])
        confirm = QMessageBox.question(
            self, "Confirm Driver Cleanup",
            f"Found {len(superseded)} superseded driver package(s) that are safe to remove "
            f"(the currently active driver for each device is never touched):\n\n{names}\n\n"
            "Remove these now?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            return
        removed, errors = driver_cleanup.clean_superseded_drivers(dry_run=False)
        QMessageBox.information(self, "Driver Cleanup", f"Removed {removed} superseded driver package(s). Errors: {errors}")

    def _run_temp_install_cleanup(self):
        result = scanner_service.scan_temp_install_files()
        if result.file_count == 0:
            QMessageBox.information(self, "Temporary Installation Files", "No leftover installer files were found.")
            return
        confirm = QMessageBox.question(
            self, "Confirm Cleanup",
            f"Delete {result.file_count:,} leftover installer file(s) "
            f"({scanner_service.format_bytes(result.size_bytes)})?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            return
        outcome = cleaner_service.clean_temp_install_files(dry_run=False)
        QMessageBox.information(
            self, "Temporary Installation Files",
            f"Deleted {outcome.files_deleted:,} files — {scanner_service.format_bytes(outcome.bytes_freed)} recovered."
        )

    def _build_right_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        overview_card = Card("Maintenance Overview")
        overview_card.add_widget(self._label("🛡  Cleaning-only tasks — no troubleshooting tools here.", theme.STATUS_SUCCESS))
        layout.addWidget(overview_card)

        desc_card = Card("Description")
        desc_card.add_widget(self._label(
            "Component Cleanup and Driver Cleanup use the official DISM and "
            "pnputil tools — no direct file or registry manipulation. "
            "Temporary Installation Files only removes recognizable installer "
            "leftovers (*.tmp, *.msi, *.msp), never arbitrary temp files."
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
