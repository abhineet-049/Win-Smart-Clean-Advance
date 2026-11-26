"""
ui/dialogs/password_dialogs.py
================================
ChangePasswordDialog — current/new/confirm fields, per-field show/hide
toggle, a live strength meter, validated against services.auth.

EnterPasswordDialog — the startup lock screen shown when Settings >
Password Protection is enabled and a password has been set, validated the
same way.

Both match the reference screenshots' neon "current password / lock"
visual language, built on the shared CyberDialog shell.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QLabel, QLineEdit, QPushButton, QHBoxLayout, QVBoxLayout, QWidget, QFrame,
)

import app_config
from ui import theme
from ui.dialogs.cyber_dialog import CyberDialog
from ui.widgets.icon_ring import IconRing
from services import auth


def _password_field(placeholder: str) -> tuple[QWidget, QLineEdit, QPushButton]:
    """Builds a bordered password row: lock glyph + QLineEdit + eye toggle."""
    row = QFrame()
    row.setStyleSheet(
        f"QFrame {{ background: {theme.BG_INPUT}; border: 1px solid {theme.BORDER_BRIGHT};"
        f" border-radius: 6px; }}"
        f"QFrame:hover {{ border-color: {theme.ACCENT}; }}"
    )
    h = QHBoxLayout(row)
    h.setContentsMargins(12, 4, 10, 4)
    h.setSpacing(10)

    lock = QLabel("🔒")
    lock.setStyleSheet(f"color: {theme.ACCENT}; font-size: 15px; border: none; background: transparent;")
    h.addWidget(lock)

    edit = QLineEdit()
    edit.setPlaceholderText(placeholder)
    edit.setEchoMode(QLineEdit.Password)
    edit.setStyleSheet(
        "QLineEdit { background: transparent; border: none; color: #e7f6fb; font-size: 13px; padding: 8px 0; }"
    )
    h.addWidget(edit, 1)

    toggle = QPushButton("👁")
    toggle.setFixedSize(28, 28)
    toggle.setCursor(Qt.PointingHandCursor)
    toggle.setStyleSheet(
        f"QPushButton {{ background: transparent; border: none; color: {theme.TEXT_SECONDARY}; font-size: 14px; }}"
        f"QPushButton:hover {{ color: {theme.ACCENT}; }}"
    )

    def _toggle_echo():
        if edit.echoMode() == QLineEdit.Password:
            edit.setEchoMode(QLineEdit.Normal)
        else:
            edit.setEchoMode(QLineEdit.Password)

    toggle.clicked.connect(_toggle_echo)
    h.addWidget(toggle)
    return row, edit, toggle


class ChangePasswordDialog(CyberDialog):
    def __init__(self, parent=None):
        super().__init__(parent, width=460)

        header = QVBoxLayout()
        header.setAlignment(Qt.AlignHCenter)
        header.addWidget(IconRing("🔒", theme.ACCENT, 96), 0, Qt.AlignHCenter)

        title = QLabel("CHANGE PASSWORD")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #ffffff; font-size: 20px; font-weight: 800; letter-spacing: 1px;")
        header.addWidget(title)

        subtitle = QLabel("Update your password to keep your account secure.")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 12px;")
        header.addWidget(subtitle)
        self.content_layout.addLayout(header)

        self._has_existing = auth.has_password()

        current_row, self.current_edit, _ = _password_field("Enter current password")
        if not self._has_existing:
            self.current_edit.setPlaceholderText("No password set yet — leave blank")
            self.current_edit.setEnabled(False)
        self.content_layout.addWidget(self._labeled("CURRENT PASSWORD", current_row))

        new_row, self.new_edit, _ = _password_field("Enter new password")
        self.content_layout.addWidget(self._labeled("NEW PASSWORD", new_row))

        confirm_row, self.confirm_edit, _ = _password_field("Confirm new password")
        self.content_layout.addWidget(self._labeled("CONFIRM NEW PASSWORD", confirm_row))

        strength_row = QHBoxLayout()
        strength_row.addWidget(self._muted("Password Strength :"))
        self.strength_label = QLabel("")
        self.strength_label.setStyleSheet("font-size: 12px; font-weight: 700;")
        strength_row.addWidget(self.strength_label)
        strength_row.addSpacing(10)
        self._segment_colors = ["#7c3aed", "#3b82f6", theme.ACCENT, theme.STATUS_SUCCESS]
        self._segments: list[QFrame] = []
        for _ in self._segment_colors:
            seg = QFrame()
            seg.setFixedHeight(6)
            seg.setMinimumWidth(36)
            seg.setStyleSheet(f"background: {theme.BORDER}; border-radius: 3px;")
            strength_row.addWidget(seg, 1)
            self._segments.append(seg)
        self.content_layout.addLayout(strength_row)

        self.new_edit.textChanged.connect(self._update_strength)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        cancel_btn = QPushButton("CANCEL")
        cancel_btn.setObjectName("SecondaryButton")
        cancel_btn.setMinimumHeight(40)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn, 1)

        update_btn = QPushButton("UPDATE PASSWORD")
        update_btn.setObjectName("PrimaryButton")
        update_btn.setMinimumHeight(40)
        update_btn.clicked.connect(self._submit)
        btn_row.addWidget(update_btn, 2)
        self.content_layout.addLayout(btn_row)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet(f"color: {theme.STATUS_HIGH}; font-size: 11px;")
        self.error_label.setAlignment(Qt.AlignCenter)
        self.content_layout.addWidget(self.error_label)

    @staticmethod
    def _labeled(label: str, row: QWidget) -> QWidget:
        wrap = QWidget()
        v = QVBoxLayout(wrap)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(4)
        l = QLabel(label)
        l.setStyleSheet(f"color: {theme.ACCENT}; font-size: 10px; font-weight: 700; letter-spacing: 1px;")
        v.addWidget(l)
        v.addWidget(row)
        return wrap

    @staticmethod
    def _muted(text: str) -> QLabel:
        l = QLabel(text)
        l.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 12px;")
        return l

    def _update_strength(self, text: str):
        label, ratio, color = auth.password_strength(text)
        self.strength_label.setText(label)
        self.strength_label.setStyleSheet(f"color: {color}; font-size: 12px; font-weight: 700;")
        filled = round(ratio * len(self._segments))
        for i, seg in enumerate(self._segments):
            seg_color = self._segment_colors[i] if i < filled else theme.BORDER
            seg.setStyleSheet(f"background: {seg_color}; border-radius: 3px;")

    def _submit(self):
        current = self.current_edit.text()
        new = self.new_edit.text()
        confirm = self.confirm_edit.text()

        if self._has_existing and not auth.verify_password(current):
            self.error_label.setText("Current password is incorrect.")
            return
        if len(new) < 4:
            self.error_label.setText("New password must be at least 4 characters.")
            return
        if new != confirm:
            self.error_label.setText("New password and confirmation do not match.")
            return

        auth.set_password(new)
        self.accept()


class EnterPasswordDialog(CyberDialog):
    """Startup lock screen. .exec() returns QDialog.Accepted only when the
    correct password was entered and Unlock was clicked."""

    def __init__(self, parent=None):
        super().__init__(parent, width=480)
        self.setWindowModality(Qt.ApplicationModal)

        header = QVBoxLayout()
        header.setAlignment(Qt.AlignHCenter)
        header.addWidget(IconRing("🔒", theme.ACCENT, 100), 0, Qt.AlignHCenter)

        title = QLabel("Enter Password")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #ffffff; font-size: 22px; font-weight: 800;")
        header.addWidget(title)

        subtitle = QLabel("Please enter your password to continue")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 12px;")
        header.addWidget(subtitle)
        self.content_layout.addLayout(header)

        row, self.password_edit, _ = _password_field("Enter your password")
        self.password_edit.returnPressed.connect(self._try_unlock)
        self.content_layout.addWidget(row)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet(f"color: {theme.STATUS_HIGH}; font-size: 11px;")
        self.error_label.setAlignment(Qt.AlignCenter)
        self.content_layout.addWidget(self.error_label)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        unlock_btn = QPushButton("Unlock")
        unlock_btn.setObjectName("PrimaryButton")
        unlock_btn.setMinimumHeight(42)
        unlock_btn.clicked.connect(self._try_unlock)
        btn_row.addWidget(unlock_btn, 1)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("SecondaryButton")
        cancel_btn.setMinimumHeight(42)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn, 1)
        self.content_layout.addLayout(btn_row)

        footnote = QLabel(f"🛡  Access to {app_config.TOOL_NAME} is protected")
        footnote.setAlignment(Qt.AlignCenter)
        footnote.setStyleSheet(f"color: {theme.TEXT_MUTED}; font-size: 10px;")
        self.content_layout.addWidget(footnote)

    def _try_unlock(self):
        if auth.verify_password(self.password_edit.text()):
            self.accept()
        else:
            self.error_label.setText("Incorrect password. Please try again.")
            self.password_edit.clear()
            self.password_edit.setFocus()
