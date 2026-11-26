"""
ui/pages/settings.py
======================
Settings page: General Settings (Language/Theme dropdowns + custom
ToggleSwitch controls — Qt has no native toggle, see widgets/toggle_switch.py),
Password Settings (radio buttons + Change Password), Report Settings
(auto-save toggle, format dropdown, folder path). All defaults are read
from app_config so branding/paths stay centralized.
"""

import os
import subprocess
import platform

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QComboBox, QLineEdit,
    QPushButton, QRadioButton, QButtonGroup, QFileDialog, QMessageBox,
)

import app_config
from ui import theme
from ui.pages.base_page import BasePage
from ui.widgets.card import Card
from ui.widgets.toggle_switch import ToggleSwitch
from ui.dialogs.password_dialogs import ChangePasswordDialog
from services import auth

IS_WINDOWS = platform.system() == "Windows"


class SettingsPage(BasePage):
    def __init__(self, parent=None, status_bar=None):
        super().__init__(parent, status_bar=status_bar)
        self.build_header("⚙", "Settings", "Customize application behavior and preferences.")

        general_card = Card("General Settings")
        general_card.add_layout(self._combo_row("Language", [app_config.LANGUAGE, "Spanish", "French", "German", "Hindi"]))
        general_card.add_layout(self._combo_row("Theme", [app_config.THEME, "Dark (Green)", "Dark (Purple)", "Light"]))
        self.startup_toggle = self._toggle_row(general_card, "Run at Windows Startup", False)
        self.tray_toggle = self._toggle_row(general_card, "Minimize to System Tray", True)
        self.layout_root.addWidget(general_card)

        password_card = Card("Password Settings")
        radio_row = QHBoxLayout()
        radio_row.addWidget(self._label("Password Protection:"))
        radio_row.addSpacing(12)
        self.enable_radio = QRadioButton("Enable")
        self.disable_radio = QRadioButton("Disable")
        protection_on = auth.is_protection_enabled()
        self.enable_radio.setChecked(protection_on)
        self.disable_radio.setChecked(not protection_on)
        group = QButtonGroup(self)
        group.addButton(self.enable_radio)
        group.addButton(self.disable_radio)
        self.enable_radio.toggled.connect(lambda checked: checked and auth.set_protection_enabled(True))
        self.disable_radio.toggled.connect(lambda checked: checked and auth.set_protection_enabled(False))
        radio_row.addWidget(self.enable_radio)
        radio_row.addWidget(self.disable_radio)
        radio_row.addStretch(1)
        password_card.add_layout(radio_row)

        change_pw_row = QHBoxLayout()
        change_pw_row.addWidget(self._label("Change Password:"))
        change_pw_row.addStretch(1)
        change_pw_btn = QPushButton("CHANGE PASSWORD")
        change_pw_btn.setObjectName("SecondaryButton")
        change_pw_btn.clicked.connect(self._change_password)
        change_pw_row.addWidget(change_pw_btn)
        password_card.add_layout(change_pw_row)
        self.layout_root.addWidget(password_card)

        report_card = Card("Report Settings")
        self.autosave_toggle = self._toggle_row(report_card, "Save Reports Automatically", True)
        report_card.add_layout(self._combo_row("Report Format", ["HTML", "PDF", "CSV"]))

        folder_row = QHBoxLayout()
        folder_row.addWidget(self._label("Reports Folder:"))
        self.folder_edit = QLineEdit(app_config.REPORTS_FOLDER)
        folder_row.addWidget(self.folder_edit, 1)
        browse_btn = QPushButton("📁")
        browse_btn.setFixedWidth(36)
        browse_btn.clicked.connect(self._browse_folder)
        folder_row.addWidget(browse_btn)
        report_card.add_layout(folder_row)

        open_folder_btn = QPushButton("OPEN REPORTS FOLDER")
        open_folder_btn.setObjectName("SecondaryButton")
        open_folder_btn.clicked.connect(self._open_reports_folder)
        report_card.add_widget(open_folder_btn)
        self.layout_root.addWidget(report_card)

        self.add_stretch_end()
        self.right_panel_widget = QWidget()

    # ------------------------------------------------------------------
    def _combo_row(self, label: str, options: list[str]) -> QHBoxLayout:
        row = QHBoxLayout()
        row.addWidget(self._label(label + ":"))
        row.addStretch(1)
        combo = QComboBox()
        combo.addItems(options)
        combo.setFixedWidth(220)
        row.addWidget(combo)
        return row

    def _toggle_row(self, card: Card, label: str, checked: bool) -> ToggleSwitch:
        row = QHBoxLayout()
        row.addWidget(self._label(label + ":"))
        row.addStretch(1)
        toggle = ToggleSwitch(checked=checked)
        row.addWidget(toggle)
        card.add_layout(row)
        return toggle

    def _change_password(self):
        dialog = ChangePasswordDialog(self)
        if dialog.exec():
            QMessageBox.information(self, "Password Updated", "Your password has been updated successfully.")

    def _browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Reports Folder", self.folder_edit.text())
        if folder:
            self.folder_edit.setText(folder)

    def _open_reports_folder(self):
        path = self.folder_edit.text()
        os.makedirs(path, exist_ok=True)
        try:
            if IS_WINDOWS:
                os.startfile(path)  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as exc:
            QMessageBox.warning(self, "Open Reports Folder", f"Could not open folder: {exc}")

    @staticmethod
    def _label(text: str) -> QLabel:
        l = QLabel(text)
        l.setStyleSheet(f"color: {theme.TEXT_PRIMARY}; font-size: 12px;")
        return l
