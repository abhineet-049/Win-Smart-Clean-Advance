"""
ui/dialogs/task_confirm_dialog.py
====================================
The Sci-Fi task-confirmation dialog from Problem 4 in the build brief —
matching the reference "Clean Recycle Bin?" / "Start Advanced Cleaning?" /
"Start Quick Clean" screenshots: eyebrow icon+title, a big glowing ring
icon, bold heading, description, a row of stat boxes (items/size/time/
risk), an info/warning callout, and 2-3 clearly labeled action buttons
each with a subtitle — all built once here and reused for every
confirmable action across the app (Scan, Clean, Advanced Clean, Privacy,
Browsers, Storage, Maintenance, Expert Clean, Restore, Reset, Delete,
Export, Cancel, Exit).
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QPushButton, QHBoxLayout, QVBoxLayout, QFrame

from ui import theme
from ui.dialogs.cyber_dialog import CyberDialog
from ui.widgets.icon_ring import IconRing


class TaskConfirmDialog(CyberDialog):
    def __init__(
        self,
        eyebrow_icon: str,
        eyebrow_title: str,
        heading: str,
        description: str,
        stats: list[tuple[str, str, str]],          # (icon, label, value)
        primary_text: str,
        primary_subtitle: str = "",
        secondary_text: str = "CANCEL",
        secondary_subtitle: str = "",
        tertiary_text: str | None = None,
        tertiary_subtitle: str = "",
        safety_note: str | None = None,
        safety_icon: str = "🛡",
        main_icon: str = "🧹",
        accent: str = theme.ACCENT,
        parent=None,
    ):
        super().__init__(parent, width=560)
        self.result_action: str | None = None   # "primary" / "secondary" / "tertiary"

        # ---- eyebrow row ----
        eyebrow = QHBoxLayout()
        eyebrow_badge = QFrame()
        eyebrow_badge.setStyleSheet(
            f"background: rgba(34,211,238,0.10); border: 1px solid {accent}; border-radius: 8px;"
        )
        eb_layout = QHBoxLayout(eyebrow_badge)
        eb_layout.setContentsMargins(10, 6, 10, 6)
        eb_icon = QLabel(eyebrow_icon)
        eb_icon.setStyleSheet(f"color: {accent}; font-size: 15px; border: none; background: transparent;")
        eb_layout.addWidget(eb_icon)
        eb_title = QLabel(eyebrow_title.upper())
        eb_title.setStyleSheet(f"color: {accent}; font-size: 12px; font-weight: 700; letter-spacing: 1px; border: none; background: transparent;")
        eb_layout.addWidget(eb_title)
        eyebrow.addWidget(eyebrow_badge)
        eyebrow.addStretch(1)
        self.content_layout.addLayout(eyebrow)

        # ---- big icon + heading + description ----
        header = QVBoxLayout()
        header.setAlignment(Qt.AlignHCenter)
        header.addWidget(IconRing(main_icon, accent, 100), 0, Qt.AlignHCenter)

        heading_label = QLabel(heading)
        heading_label.setAlignment(Qt.AlignCenter)
        heading_label.setWordWrap(True)
        heading_label.setStyleSheet("color: #ffffff; font-size: 22px; font-weight: 800;")
        header.addWidget(heading_label)

        desc_label = QLabel(description)
        desc_label.setAlignment(Qt.AlignCenter)
        desc_label.setWordWrap(True)
        desc_label.setTextFormat(Qt.RichText)
        desc_label.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 13px;")
        header.addWidget(desc_label)
        self.content_layout.addLayout(header)

        # ---- stat boxes ----
        if stats:
            stats_row = QHBoxLayout()
            stats_row.setSpacing(10)
            for icon, label, value in stats:
                stats_row.addWidget(self._stat_box(icon, label, value, accent))
            self.content_layout.addLayout(stats_row)

        # ---- safety/info callout ----
        if safety_note:
            callout = QFrame()
            callout.setStyleSheet(
                f"background: rgba(34,211,238,0.06); border: 1px solid {theme.BORDER_BRIGHT}; border-radius: 8px;"
            )
            cl = QHBoxLayout(callout)
            cl.setContentsMargins(14, 10, 14, 10)
            icon_l = QLabel(safety_icon)
            icon_l.setStyleSheet(f"color: {accent}; font-size: 16px; border: none; background: transparent;")
            cl.addWidget(icon_l)
            text_l = QLabel(safety_note)
            text_l.setWordWrap(True)
            text_l.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 12px; border: none; background: transparent;")
            cl.addWidget(text_l, 1)
            self.content_layout.addWidget(callout)

        # ---- footer buttons ----
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        if tertiary_text:
            tertiary_btn = self._action_button(tertiary_text, tertiary_subtitle, "SecondaryButton")
            tertiary_btn.clicked.connect(lambda: self._finish("tertiary"))
            btn_row.addWidget(tertiary_btn)

        secondary_btn = self._action_button(secondary_text, secondary_subtitle, "SecondaryButton")
        secondary_btn.clicked.connect(lambda: self._finish("secondary"))
        btn_row.addWidget(secondary_btn)

        primary_btn = self._action_button(primary_text, primary_subtitle, "PrimaryButton")
        primary_btn.clicked.connect(lambda: self._finish("primary"))
        btn_row.addWidget(primary_btn, 1)

        self.content_layout.addLayout(btn_row)

    def _finish(self, action: str):
        self.result_action = action
        if action == "primary":
            self.accept()
        else:
            self.reject()

    def confirmed(self) -> bool:
        return self.result_action == "primary"

    @staticmethod
    def _stat_box(icon: str, label: str, value: str, accent: str) -> QFrame:
        box = QFrame()
        box.setObjectName("Card")
        v = QVBoxLayout(box)
        v.setContentsMargins(12, 10, 12, 10)
        v.setSpacing(4)
        icon_label = QLabel(icon)
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setStyleSheet(f"color: {accent}; font-size: 16px;")
        v.addWidget(icon_label)
        value_label = QLabel(value)
        value_label.setAlignment(Qt.AlignCenter)
        value_label.setWordWrap(True)
        value_label.setStyleSheet(f"color: {accent}; font-size: 15px; font-weight: 800;")
        v.addWidget(value_label)
        label_label = QLabel(label)
        label_label.setAlignment(Qt.AlignCenter)
        label_label.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 9px; letter-spacing: 0.5px;")
        v.addWidget(label_label)
        return box

    @staticmethod
    def _action_button(text: str, subtitle: str, object_name: str) -> QPushButton:
        label = f"{text}\n{subtitle}" if subtitle else text
        btn = QPushButton(label)
        btn.setObjectName(object_name)
        btn.setMinimumHeight(52)
        btn.setCursor(Qt.PointingHandCursor)
        return btn
