"""
ui/pages/expert_clean.py
===========================
Expert Clean — "High Risk / Use with Caution" tier (NEW page per Problem 2
in the build brief). Every action here is real, but deliberately more
conservative than its label suggests:

  - Registry Cleaner is SCAN-ONLY (lists candidates, never auto-deletes —
    see services/expert_tools.py and SECURITY_AUDIT.md)
  - Startup Entries / Scheduled Tasks / Services are list + disable only,
    never delete
  - WinSxS Cleanup and Driver Packages here are the AGGRESSIVE variants
    (see services/expert_tools.py docstrings for how they differ from
    Maintenance's conservative versions)
  - Secure File Shredder operates only on files the user explicitly picks
  - Free Space Wipe uses the official cipher.exe /w tool
"""

import platform
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QMessageBox, QFileDialog

from ui import theme
from ui.pages.base_page import BasePage
from ui.dialogs.task_confirm_dialog import TaskConfirmDialog
from ui.widgets.card import Card
from services import expert_tools

IS_WINDOWS = platform.system() == "Windows"


class ExpertCleanPage(BasePage):
    def __init__(self, parent=None, status_bar=None):
        super().__init__(parent, status_bar=status_bar)
        self.build_header("☢", "Expert Clean",
                           "High-risk system tools. Review carefully before running — use with caution.")

        warning = QLabel("⚠  These tools make deeper system changes than Quick/Advanced Clean. "
                          "A System Restore Point is strongly recommended before proceeding.")
        warning.setWordWrap(True)
        warning.setStyleSheet(f"color: {theme.STATUS_MEDIUM}; font-size: 12px; font-weight: 600;")
        self.layout_root.addWidget(warning)

        rows = [
            dict(key="registry_cleaner", icon="🗝", name="Registry Cleaner",
                 desc="Scans for orphaned uninstall entries. Detect-only — nothing is deleted automatically.",
                 risk="HIGH", action_label="SCAN ONLY", handler=self._scan_registry),
            dict(key="startup_entries", icon="🚀", name="Startup Entries",
                 desc="Lists programs that start with Windows. Disable only — never deleted.",
                 risk="MEDIUM", action_label="VIEW", handler=self._view_startup),
            dict(key="scheduled_tasks", icon="🗓", name="Scheduled Tasks",
                 desc="Lists user-created scheduled tasks (never OS-critical tasks). Disable only.",
                 risk="MEDIUM", action_label="VIEW", handler=self._view_scheduled_tasks),
            dict(key="services_cleanup", icon="⚙", name="Services Cleanup",
                 desc="Lists inactive services for your review. Nothing is stopped/removed automatically.",
                 risk="MEDIUM", action_label="VIEW", handler=self._view_services),
            dict(key="winsxs_cleanup", icon="🧩", name="WinSxS Cleanup (Deep)",
                 desc="Permanently removes superseded update components (/ResetBase — cannot be undone).",
                 risk="HIGH", action_label="RUN NOW", handler=self._run_winsxs),
            dict(key="driver_packages", icon="🖴", name="Driver Packages (Aggressive)",
                 desc="Removes all non-active driver packages, including drivers for currently unplugged devices.",
                 risk="HIGH", action_label="SCAN & CLEAN", handler=self._run_driver_packages),
            dict(key="file_shredder", icon="🔥", name="Secure File Shredder",
                 desc="Permanently shreds files YOU select. Never scans your system automatically.",
                 risk="HIGH", action_label="CHOOSE FILES", handler=self._run_shredder),
            dict(key="free_space_wipe", icon="🧽", name="Free Space Wipe",
                 desc="Overwrites free disk space (official cipher.exe /w tool) — never touches existing files.",
                 risk="MEDIUM", action_label="RUN NOW", handler=self._run_wipe),
        ]

        from ui.widgets.action_table import ActionTable
        self._action_rows = rows
        self._row_data = [{"name": r["name"], "desc": r["desc"], "risk": r["risk"], "files": "—", "size": "—"} for r in rows]
        self.table = ActionTable(rows)
        self.table.setMinimumHeight(420)
        self.layout_root.addWidget(self.table)

        self.footer_btn = self.build_footer(
            [("Total Items", "8 Items"), ("Risk Level", "HIGH")],
            "RUN SELECTED",
            on_click=self._run_selected,
        )
        self.right_panel_widget = self._build_right_panel()

    def _run_selected(self):
        checked = self.table.checked_rows()
        if not checked:
            QMessageBox.information(self, "Nothing selected", "Please select at least one item to run.")
            return
        dialog = TaskConfirmDialog(
            eyebrow_icon="☢", eyebrow_title="Expert Clean",
            heading="Run High-Risk Actions?",
            description=f"You are about to run <b>{len(checked)} HIGH-RISK item(s)</b>. "
                        f"<span style='color:{theme.STATUS_HIGH};'>These make deeper system changes "
                        f"than Quick/Advanced Clean.</span>",
            stats=[("☢", "Items", str(len(checked))), ("⚠", "Risk Level", "HIGH")],
            primary_text="CONTINUE", primary_subtitle="I understand the risk",
            secondary_text="CANCEL", secondary_subtitle="Do not proceed",
            safety_note="A System Restore Point is strongly recommended before proceeding.",
            main_icon="☢", accent=theme.STATUS_HIGH,
            parent=self,
        )
        dialog.exec()

        if not dialog.confirmed():
            return
        for i in checked:
            handler = self._action_rows[i].get("handler")
            if handler:
                handler()

    # ------------------------------------------------------------------
    def _scan_registry(self):
        results = expert_tools.scan_orphaned_uninstall_keys()
        if not results:
            QMessageBox.information(self, "Registry Cleaner",
                                     "No orphaned uninstall entries found (or unavailable on this platform).")
            return
        text = "\n".join(f"• {r['display_name']}  →  {r['key_path']}" for r in results[:15])
        QMessageBox.information(
            self, "Registry Cleaner — Detected (review only)",
            f"Found {len(results)} orphaned entrie(s). This tool does not delete "
            f"registry entries automatically — please review and remove manually "
            f"via regedit if desired:\n\n{text}"
        )

    def _view_startup(self):
        entries = expert_tools.list_startup_entries()
        if not entries:
            QMessageBox.information(self, "Startup Entries", "No startup entries found (or unavailable here).")
            return
        text = "\n".join(f"• {e['name']} ({e['scope']}): {e['command']}" for e in entries[:15])
        QMessageBox.information(self, "Startup Entries", text)

    def _view_scheduled_tasks(self):
        tasks = expert_tools.list_user_scheduled_tasks()
        if not tasks:
            QMessageBox.information(self, "Scheduled Tasks", "No user-level scheduled tasks found.")
            return
        text = "\n".join(f"• {t}" for t in tasks[:20])
        QMessageBox.information(self, "Scheduled Tasks (root-level only)", text)

    def _view_services(self):
        services = expert_tools.list_non_critical_stopped_services()
        if not services:
            QMessageBox.information(self, "Services", "No inactive services found (or unavailable here).")
            return
        text = "\n".join(f"• {s['display_name']} ({s['name']})" for s in services[:20])
        QMessageBox.information(self, "Inactive Services (view only)", text)

    def _run_winsxs(self):
        dialog = TaskConfirmDialog(
            eyebrow_icon="🧩", eyebrow_title="WinSxS Cleanup",
            heading="Permanently Reset Component Store?",
            description="This PERMANENTLY removes superseded update components using "
                        f"<b>/ResetBase</b>. <span style='color:{theme.STATUS_HIGH};'>After this, you cannot "
                        f"uninstall the current cumulative update. This cannot be undone.</span>",
            stats=[("🧩", "Scope", "Component Store"), ("⚠", "Risk Level", "HIGH")],
            primary_text="RESET & CLEAN", primary_subtitle="Permanent, irreversible",
            secondary_text="CANCEL", secondary_subtitle="Do not proceed",
            main_icon="🧩", accent=theme.STATUS_HIGH,
            parent=self,
        )
        dialog.exec()

        if not dialog.confirmed():
            return
        expert_tools.run_winsxs_reset_base(dry_run=False)
        QMessageBox.information(self, "WinSxS Cleanup", "Component cleanup with /ResetBase has been started.")

    def _run_driver_packages(self):
        packages = expert_tools.list_all_removable_driver_packages()
        confirm = QMessageBox.warning(
            self, "Aggressive Driver Cleanup",
            f"This will remove all non-active driver packages ({len(packages)} found), "
            "including drivers for devices that are currently unplugged. "
            "If you reconnect such a device later, Windows will need to "
            "redownload its driver.\n\nContinue?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            return
        removed, errors = expert_tools.remove_all_non_active_drivers(dry_run=False)
        QMessageBox.information(self, "Driver Packages", f"Removed {removed} package(s). Errors: {errors}")

    def _run_shredder(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Select files to permanently shred")
        if not files:
            return
        confirm = QMessageBox.warning(
            self, "Confirm Secure Shred",
            f"Permanently shred {len(files)} selected file(s)? This cannot be undone.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            return
        succeeded, failed = expert_tools.shred_files(files, passes=3, dry_run=False)
        QMessageBox.information(self, "Secure File Shredder", f"Shredded {succeeded} file(s). Failed: {failed}")

    def _run_wipe(self):
        confirm = QMessageBox.question(
            self, "Free Space Wipe",
            "This overwrites currently-free disk space using cipher.exe /w. "
            "It does not touch any existing files, but can take a long time "
            "on large drives.\n\nContinue?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            return
        expert_tools.wipe_free_space("C:", dry_run=False)
        QMessageBox.information(self, "Free Space Wipe", "Free space wipe has been started in the background.")

    def _build_right_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        risk_card = Card("Risk Level Information")
        risk_card.add_widget(self._label(
            "⚠  Expert Clean tools make deeper, sometimes irreversible system "
            "changes. Review each item's description before running it.",
            theme.STATUS_MEDIUM,
        ))
        layout.addWidget(risk_card)

        safety_card = Card("Built-in Safeguards")
        for text in (
            "Registry Cleaner never deletes automatically — scan only",
            "Startup/Tasks/Services: disable only, never delete",
            "File Shredder only touches files you explicitly pick",
            "Free Space Wipe never touches existing files",
        ):
            safety_card.add_widget(self._label("✓  " + text, theme.STATUS_SUCCESS))
        layout.addWidget(safety_card)

        layout.addStretch(1)
        return panel

    @staticmethod
    def _label(text: str, color: str = theme.TEXT_SECONDARY) -> QLabel:
        l = QLabel(text)
        l.setWordWrap(True)
        l.setStyleSheet(f"color: {color}; font-size: 11px;")
        return l
