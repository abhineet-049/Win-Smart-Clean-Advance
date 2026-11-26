"""
ui/pages/browsers.py
=====================
Browser Cleanup — auto-detects installed browsers (services.browser_detect)
and shows one expandable card per detected browser, each with its own
items table (Internet Cache, Cookies, Browsing History, Download History,
Session Files, Saved Form Data, Saved Passwords [opt-in], Site Permissions,
IndexedDB/Local Storage, Service Worker Cache). Browsers that aren't
installed are simply never shown — no placeholder rows for missing apps.

Saved Passwords is never pre-checked and is called out with an extra
confirmation before cleaning, on top of the normal unchecked-by-default
behavior every table already has.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QFrame, QMessageBox, QToolButton
)

from ui import theme
from ui.pages.base_page import BasePage
from ui.dialogs.task_confirm_dialog import TaskConfirmDialog
from ui.widgets.card import Card
from ui.widgets.items_table import ItemsTable
from services import browser_detect as bd
from services import scanner as scanner_service
from services.worker_threads import ScanWorker

ITEM_ICONS = {
    "cache": "🌐", "cookies": "🍪", "history": "🕒", "downloads": "⬇",
    "sessions": "🔗", "formdata": "✏", "passwords": "🔑",
    "permissions": "🛡", "storage": "🗃", "service_worker": "⚙",
}


class BrowserCard(QFrame):
    """One expandable card per detected browser, with its own ItemsTable."""

    clean_requested = Signal(dict, list)  # browser dict, list of item_keys

    def __init__(self, browser: dict, parent=None):
        super().__init__(parent)
        self.browser = browser
        self.setObjectName("Card")
        self._expanded = True

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 16)
        root.setSpacing(10)

        header = QHBoxLayout()
        icon = QLabel("🌐")
        icon.setStyleSheet("font-size: 18px;")
        header.addWidget(icon)
        name = QLabel(browser["name"].upper())
        name.setObjectName("CardTitle")
        header.addWidget(name)
        header.addStretch(1)

        self.toggle_btn = QToolButton()
        self.toggle_btn.setText("▾")
        self.toggle_btn.setStyleSheet(f"color: {theme.ACCENT}; font-size: 14px; border: none;")
        self.toggle_btn.setCursor(Qt.PointingHandCursor)
        self.toggle_btn.clicked.connect(self._toggle_expanded)
        header.addWidget(self.toggle_btn)
        root.addLayout(header)

        rows = []
        self._row_keys = []
        for item_key, item in bd.get_browser_items(browser).items():
            rows.append({
                "icon": ITEM_ICONS.get(item_key, "•"),
                "name": item["name"],
                "desc": item["desc"],
                "files": "—", "size": "—",
                "risk": "MEDIUM" if item_key == "passwords" else "LOW",
                "note": "Requires explicit selection" if item_key == "passwords" else "Safe to remove",
            })
            self._row_keys.append(item_key)

        self.table = ItemsTable(rows, note_header="DESCRIPTION")
        self.table.setMinimumHeight(340)
        root.addWidget(self.table)

        footer = QHBoxLayout()
        select_all_btn = QPushButton("SELECT ALL")
        select_all_btn.setObjectName("SecondaryButton")
        select_all_btn.clicked.connect(lambda: self.table.set_all_checked(True))
        footer.addWidget(select_all_btn)

        deselect_btn = QPushButton("DESELECT ALL")
        deselect_btn.setObjectName("SecondaryButton")
        deselect_btn.clicked.connect(lambda: self.table.set_all_checked(False))
        footer.addWidget(deselect_btn)
        footer.addStretch(1)

        clean_btn = QPushButton(f"🧹  CLEAN {browser['name'].upper()}")
        clean_btn.setObjectName("PrimaryButton")
        clean_btn.clicked.connect(self._on_clean_clicked)
        footer.addWidget(clean_btn)
        root.addLayout(footer)

        disclaimer = QLabel("Bookmarks, extensions, and the browser profile itself are never touched.")
        disclaimer.setStyleSheet(f"color: {theme.TEXT_MUTED}; font-size: 10px;")
        root.addWidget(disclaimer)

    def _toggle_expanded(self):
        self._expanded = not self._expanded
        self.table.setVisible(self._expanded)
        self.toggle_btn.setText("▾" if self._expanded else "▸")

    def _on_clean_clicked(self):
        checked = self.table.checked_rows()
        if not checked:
            QMessageBox.information(self, "Nothing selected", "Select at least one item to clean.")
            return
        keys = [self._row_keys[i] for i in checked]
        if "passwords" in keys:
            dialog = TaskConfirmDialog(
                eyebrow_icon="🔑", eyebrow_title="Saved Passwords",
                heading="Delete Saved Passwords?",
                description=f"You selected <b>Saved Passwords</b> for {self.browser['name']}. "
                            f"<span style='color:{theme.STATUS_HIGH};'>This permanently removes all saved logins "
                            f"for this browser and cannot be undone.</span>",
                stats=[("🔑", "Browser", self.browser["name"]), ("⚠", "Risk Level", "HIGH")],
                primary_text="DELETE PASSWORDS", primary_subtitle="Permanent removal",
                secondary_text="CANCEL", secondary_subtitle="Keep passwords",
                main_icon="🔑", accent=theme.STATUS_HIGH,
                parent=self,
            )
            dialog.exec()

            if not dialog.confirmed():
                return
        self.clean_requested.emit(self.browser, keys)

    def run_scan(self):
        for i, item_key in enumerate(self._row_keys):
            count, size = bd.scan_browser_item(self.browser, item_key)
            size_text = scanner_service.format_bytes(size)
            self.table.item(i, 1).setText(f"{count:,}")
            self.table.item(i, 2).setText(size_text)


class BrowsersPage(BasePage):
    def __init__(self, parent=None, status_bar=None):
        super().__init__(parent, status_bar=status_bar)
        self.build_header("🌐", "Browser Cleanup",
                           "Automatically detected browsers on this PC. Only installed browsers are shown.")

        self.cards: list[BrowserCard] = []
        self.browsers = bd.detect_installed_browsers()

        if not self.browsers:
            empty = QLabel("No supported browsers were detected on this system.")
            empty.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 13px;")
            self.layout_root.addWidget(empty)
        else:
            for browser in self.browsers:
                card = BrowserCard(browser)
                card.clean_requested.connect(self._on_card_clean)
                self.cards.append(card)
                self.layout_root.addWidget(card)

        self.add_stretch_end()
        self.right_panel_widget = self._build_right_panel()

    # ------------------------------------------------------------------
    def on_scan(self):
        if self.status_bar:
            self.status_bar.set_status("SCANNING", "Scanning detected browsers…", theme.ACCENT)
        for card in self.cards:
            card.run_scan()
        if self.status_bar:
            self.status_bar.set_status("READY", "Idle")

    def on_select_all(self):
        for card in self.cards:
            card.table.set_all_checked(True)

    def on_deselect_all(self):
        for card in self.cards:
            card.table.set_all_checked(False)

    def on_clean(self):
        if not self.cards:
            return
        dialog = TaskConfirmDialog(
            eyebrow_icon="🌐", eyebrow_title="Browser Cleanup",
            heading="Clean All Selected Items?",
            description=f"This will clean the selected items across <b>{len(self.cards)} browser(s)</b>.",
            stats=[("🌐", "Browsers", str(len(self.cards))), ("🛡", "Risk Level", "LOW")],
            primary_text="START CLEANING", primary_subtitle="Proceed with cleanup",
            secondary_text="CANCEL", secondary_subtitle="Do not clean",
            safety_note="Bookmarks, extensions, and browser profiles are never touched.",
            main_icon="🌐",
            parent=self,
        )
        dialog.exec()

        if not dialog.confirmed():
            return
        for card in self.cards:
            checked = card.table.checked_rows()
            if checked:
                keys = [card._row_keys[i] for i in checked]
                self._clean_browser(card, keys)

    def _on_card_clean(self, browser: dict, keys: list[str]):
        card = next(c for c in self.cards if c.browser["key"] == browser["key"])
        self._clean_browser(card, keys)

    def _clean_browser(self, card: "BrowserCard", keys: list[str]):
        if self.status_bar:
            self.status_bar.set_status("CLEANING", f"Cleaning {card.browser['name']}…", theme.STATUS_MEDIUM)
        total_files, total_bytes = 0, 0
        for item_key in keys:
            deleted, freed, errors = bd.clean_browser_item(card.browser, item_key, dry_run=False)
            total_files += deleted
            total_bytes += freed
        card.run_scan()
        if self.status_bar:
            self.status_bar.set_status("READY", "Idle")
            self.status_bar.set_space_recovered(scanner_service.format_bytes(total_bytes))
        try:
            from services import report_store
            report_store.init_db()
            report_store.add_history_entry("clean", f"Browsers/{card.browser['name']}", total_files, total_bytes)
        except Exception:
            pass

    def on_stop(self):
        if self.status_bar:
            self.status_bar.set_status("READY", "Idle")

    def on_export_report(self):
        rows = []
        for card in self.cards:
            for i, key in enumerate(card._row_keys):
                rows.append({"name": f"{card.browser['name']} — {card.table.item(i,0)}",
                             "files": "—", "size": "—", "risk": "LOW"})
        from services import report_store
        return report_store.export_html_report("Browsers", rows, 0, "—")

    def _build_right_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        info_card = Card("Detected Browsers")
        if self.browsers:
            for b in self.browsers:
                row = QHBoxLayout()
                row.addWidget(self._label("🌐 " + b["name"]))
                row.addStretch(1)
                row.addWidget(self._label("Detected", theme.STATUS_SUCCESS))
                info_card.add_layout(row)
        else:
            info_card.add_widget(self._label("No browsers detected on this system."))
        layout.addWidget(info_card)

        desc_card = Card("Description")
        desc_card.add_widget(self._label(
            "Only browsers actually installed on this PC are shown. Bookmarks, "
            "extensions, and saved passwords are never removed unless you "
            "explicitly select them."
        ))
        layout.addWidget(desc_card)

        layout.addStretch(1)
        return panel

    @staticmethod
    def _label(text: str, color: str = None) -> QLabel:
        l = QLabel(text)
        l.setStyleSheet(f"color: {color or theme.TEXT_SECONDARY}; font-size: 11px;")
        return l
