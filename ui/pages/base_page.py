"""
ui/pages/base_page.py
======================
Shared base class for every page. Provides:
  - build_header(): large bold uppercase page title with icon + gray subtitle
  - build_footer(): "Total Selected / Total Size" + primary action button row
  - generic on_select_all / on_deselect_all / on_export_report hooks that
    operate on whichever items/action table the page registers via
    self.table, so the global TopBar toolbar can drive any page uniformly
  - on_scan / on_clean / on_stop / on_refresh are no-ops by default and
    overridden by pages that support live scanning (Quick Clean, Advanced
    Clean, Privacy, Browsers)
"""

from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QMessageBox
import time

from ui import theme
from ui.widgets.items_table import ItemsTable
from ui.dialogs.task_complete_dialog import TaskCompleteDialog
from ui.dialogs.task_confirm_dialog import TaskConfirmDialog
from services import report_store, scanner as scanner_service
from services.worker_threads import ScanWorker, CleanWorker


class BasePage(QWidget):
    status_message = Signal(str, str, str)   # title, caption, color
    progress_update = Signal(int)
    space_update = Signal(str)

    def __init__(self, parent=None, status_bar=None):
        super().__init__(parent)
        self.status_bar = status_bar      # shared StatusBar instance (progress/space/status)
        self.table = None                 # ItemsTable or ActionTable, if any
        self.right_panel_widget: QWidget | None = None
        self.layout_root = QVBoxLayout(self)
        self.layout_root.setContentsMargins(28, 24, 28, 24)
        self.layout_root.setSpacing(16)

        # Scan/clean plumbing (only used by pages that call setup_scan_clean)
        self._categories: list[dict] = []
        self._key_index: dict[str, int] = {}
        self._scan_worker: ScanWorker | None = None
        self._clean_worker: CleanWorker | None = None
        self._on_scan_progress_cb = None   # optional callback(row_index, category)
        self._on_scan_done_cb = None       # optional callback()
        self._on_clean_done_cb = None      # optional callback(outcomes)
        self._skip_larger_than_gb = None
        self._create_restore_point = True
        self._scan_start_time: float | None = None
        self._clean_start_time: float | None = None

    # ------------------------------------------------------------------
    # Shared scan/clean behavior, used by Quick Clean / Advanced Clean /
    # Privacy / Browsers pages so the scan-thread + clean-thread wiring
    # (and its Stop/progress/space-recovered reporting) is written once.
    # ------------------------------------------------------------------
    def setup_scan_clean(self, categories: list[dict], note_header: str = "RECOMMENDATION") -> ItemsTable:
        """categories: list of dicts with keys:
            scan_key, icon, name, desc, risk, note
        Builds self.table (ItemsTable) and self._row_data kept in sync with
        live scan results, and returns the table so the page can add it to
        its own layout.
        """
        self._categories = categories
        self._row_data = []
        for cat in categories:
            self._row_data.append({
                "name": cat["name"], "desc": cat["desc"], "icon": cat["icon"],
                "risk": cat["risk"], "note": cat["note"],
                "files": cat.get("files", "—"), "size": cat.get("size", "—"),
            })
        self._key_index = {cat["scan_key"]: i for i, cat in enumerate(categories)}
        self.table = ItemsTable(list(self._row_data), note_header=note_header)
        return self.table

    def _category_display_name(self, scan_key: str) -> str:
        for cat in self._categories:
            if cat.get("scan_key") == scan_key:
                return cat.get("name", scan_key)
        return scan_key.replace("_", " ").title()

    def on_scan(self):
        if not self._categories:
            return
        self._scan_start_time = time.time()
        if self.status_bar:
            self.status_bar.set_status("SCANNING", "Analyzing selected locations…", theme.ACCENT)
            self.status_bar.start_task_timer()
            self.status_bar.set_progress(0)
        keys = [c["scan_key"] for c in self._categories]
        self._scan_worker = ScanWorker(keys)
        self._scan_worker.category_done.connect(self._on_category_scanned)
        self._scan_worker.progress.connect(self._on_scan_progress)
        self._scan_worker.finished_scan.connect(self._on_scan_finished)
        self._scan_worker.start()

    def _on_category_scanned(self, key: str, count: int, size_bytes: int):
        idx = self._key_index.get(key)
        if idx is None:
            return
        size_text = scanner_service.format_bytes(size_bytes)
        files_text = f"{count:,}"
        self._row_data[idx]["files"] = files_text
        self._row_data[idx]["size"] = size_text
        if self.table and self.table.item(idx, 1):
            self.table.item(idx, 1).setText(files_text)
            self.table.item(idx, 2).setText(size_text)
        if self._on_scan_progress_cb:
            self._on_scan_progress_cb(idx, key)

    def _on_scan_progress(self, done: int, total: int, key: str):
        if self.status_bar and total:
            task_name = self._category_display_name(key)
            self.status_bar.set_progress(int(done / total * 100), current_task=f"Scanning: {task_name}")

    def _on_scan_finished(self, results: dict):
        if self.status_bar:
            self.status_bar.set_status("READY", "Idle")
            self.status_bar.set_progress(0)
            self.status_bar.finish_task_timer()
        if self._on_scan_done_cb:
            self._on_scan_done_cb()

    def on_stop(self):
        if self._scan_worker and self._scan_worker.isRunning():
            self._scan_worker.stop()
        if self._clean_worker and self._clean_worker.isRunning():
            self._clean_worker.stop()
        if self.status_bar:
            self.status_bar.set_status("READY", "Idle")

    def on_clean(self):
        if self.table is None:
            return
        checked = self.table.checked_rows()
        if not checked:
            QMessageBox.information(self, "Nothing selected", "Please select at least one item to clean.")
            return
        keys = [self._categories[i]["scan_key"] for i in checked]
        names = ", ".join(self._categories[i]["name"] for i in checked[:5])
        more = "" if len(checked) <= 5 else f" and {len(checked) - 5} more"

        risk_levels = [self._categories[i].get("risk", "LOW") for i in checked]
        overall_risk = "HIGH" if "HIGH" in risk_levels else ("MEDIUM" if "MEDIUM" in risk_levels else "LOW")
        est_seconds = max(5, len(checked) * 4)
        est_time = f"{est_seconds}-{est_seconds * 3} sec" if est_seconds < 60 else f"{est_seconds // 60}-{(est_seconds * 2) // 60} min"

        dialog = TaskConfirmDialog(
            eyebrow_icon="🧹", eyebrow_title=f"{self.__class__.__name__.replace('Page','')} Cleaning",
            heading="Start Cleaning?",
            description=f"This will permanently delete files from <b>{names}{more}</b>.<br>"
                        f"<span style='color:{theme.STATUS_MEDIUM};'>This action cannot be undone.</span>",
            stats=[
                ("📄", "Categories", str(len(checked))),
                ("🛡", "Risk Level", overall_risk),
                ("⏱", "Est. Time", est_time),
                ("💾", "Safety", "Restore Point ON" if self._create_restore_point else "Restore Point OFF"),
            ],
            primary_text="START CLEANING", primary_subtitle="Proceed with cleanup",
            secondary_text="CANCEL", secondary_subtitle="Do not clean",
            safety_note="A System Restore Point will be created first if enabled in Options, so changes can be reverted.",
            main_icon="🧹",
            parent=self,
        )
        dialog.exec()

        if not dialog.confirmed():
            return

        if self._create_restore_point:
            from services.cleaner import create_restore_point
            create_restore_point()

        if self.status_bar:
            self.status_bar.set_status("CLEANING", "Removing selected items…", theme.STATUS_MEDIUM)
            self.status_bar.start_task_timer()

        self._clean_start_time = time.time()
        self._clean_worker = CleanWorker(keys, dry_run=False, skip_larger_than_gb=self._skip_larger_than_gb)
        self._clean_worker.progress.connect(self._on_clean_progress)
        self._clean_worker.category_done.connect(self._on_clean_category_done)
        self._clean_worker.finished_clean.connect(self._on_clean_finished)
        self._clean_worker.start()

    def _on_clean_progress(self, percent: int, bytes_freed: int):
        if self.status_bar:
            self.status_bar.set_progress(percent)
            self.status_bar.set_space_recovered(scanner_service.format_bytes(bytes_freed))

    def _on_clean_category_done(self, key: str, files_deleted: int, bytes_freed: int):
        if self.status_bar:
            self.status_bar.task_label.setText(f"Cleaning: {self._category_display_name(key)}")
        idx = self._key_index.get(key)
        if idx is None:
            return
        self._row_data[idx]["files"] = "0"
        self._row_data[idx]["size"] = "0 B"
        if self.table and self.table.item(idx, 1):
            self.table.item(idx, 1).setText("0")
            self.table.item(idx, 2).setText("0 B")

    def _on_clean_finished(self, outcomes):
        if self.status_bar:
            self.status_bar.set_status("READY", "Idle")
            self.status_bar.set_progress(100)
            self.status_bar.finish_task_timer()
        total_files = sum(o.files_deleted for o in outcomes)
        total_bytes = sum(o.bytes_freed for o in outcomes)
        try:
            report_store.init_db()
            report_store.add_history_entry("clean", self.__class__.__name__, total_files, total_bytes)
        except Exception:
            pass
        if self._on_clean_done_cb:
            self._on_clean_done_cb(outcomes)

        elapsed = time.time() - self._clean_start_time if self._clean_start_time else 0
        dialog = TaskCompleteDialog(
            title="CLEANUP COMPLETED",
            message="All selected items have been cleaned successfully. "
                    "You can view the full report in the Reports section.",
            stat1_label="Total Time",
            stat1_value=self._format_elapsed(elapsed),
            stat2_label="Space Recovered",
            stat2_value=scanner_service.format_bytes(total_bytes),
            on_view_report=self._open_last_report,
            parent=self,
        )
        dialog.exec()

    def _open_last_report(self):
        rows = [{"name": r.get("name", ""), "files": r.get("files", "—"),
                 "size": r.get("size", "—"), "risk": r.get("risk", "LOW")}
                for r in getattr(self, "_row_data", [])]
        path = report_store.export_html_report(self.__class__.__name__, rows, 0, "—")
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    @staticmethod
    def _format_elapsed(seconds: float) -> str:
        seconds = max(0, int(seconds))
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    def setup_action_table(self, rows: list[dict], action_handler=None):
        """rows: list of dicts with keys: key, icon, name, desc, risk, action_label, handler(optional callable)
        Builds self.table (ActionTable) and self._row_data for export purposes.
        action_handler(row_index, action_label) is called when no per-row
        handler is provided.
        """
        from ui.widgets.action_table import ActionTable

        self._action_rows = rows
        self._row_data = [
            {"name": r["name"], "desc": r.get("desc", ""), "risk": r.get("risk", "LOW"),
             "files": "—", "size": "—"}
            for r in rows
        ]
        self.table = ActionTable(rows)

        def _dispatch(index: int, label: str):
            row = rows[index]
            handler = row.get("handler")
            if handler:
                handler()
            elif action_handler:
                action_handler(index, label)
            else:
                QMessageBox.information(self, row["name"], f"{label} — running {row['name']}…")

        self.table.action_triggered.connect(_dispatch)
        return self.table

    # ------------------------------------------------------------------
    def build_header(self, icon: str, title: str, subtitle: str):
        box = QVBoxLayout()
        box.setSpacing(4)
        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        icon_label = QLabel(icon)
        icon_label.setStyleSheet(f"font-size: 20px; color: {theme.ACCENT};")
        title_row.addWidget(icon_label)
        title_label = QLabel(title.upper())
        title_label.setObjectName("PageTitle")
        title_row.addWidget(title_label)
        title_row.addStretch(1)
        box.addLayout(title_row)

        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("PageSubtitle")
        box.addWidget(subtitle_label)
        self.layout_root.addLayout(box)

    def build_footer(self, left_labels: list[tuple[str, str]], button_text: str, on_click=None) -> QPushButton:
        row = QHBoxLayout()
        row.setSpacing(28)
        for label, value in left_labels:
            v = QVBoxLayout()
            v.setSpacing(2)
            l1 = QLabel(label.upper())
            l1.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 10px; font-weight: 700; letter-spacing: 1px;")
            l2 = QLabel(value)
            l2.setObjectName("_footer_value")
            l2.setStyleSheet(f"color: {theme.ACCENT}; font-size: 16px; font-weight: 700;")
            v.addWidget(l1)
            v.addWidget(l2)
            row.addLayout(v)
        row.addStretch(1)

        btn = QPushButton(f"🧹  {button_text}  ▾")
        btn.setObjectName("PrimaryButton")
        btn.setMinimumWidth(180)
        btn.setMinimumHeight(38)
        if on_click:
            btn.clicked.connect(on_click)
        row.addWidget(btn)
        self.layout_root.addLayout(row)
        return btn

    def add_stretch_end(self):
        self.layout_root.addStretch(1)

    # ------------------------------------------------------------------
    # Toolbar hooks — on_scan/on_clean/on_stop are implemented above via
    # setup_scan_clean(); pages that don't call setup_scan_clean simply
    # never populate self._categories, so those methods become no-ops.
    # ------------------------------------------------------------------
    def on_refresh(self):
        self.on_scan()

    def on_select_all(self):
        if self.table is not None:
            self.table.set_all_checked(True)

    def on_deselect_all(self):
        if self.table is not None:
            self.table.set_all_checked(False)

    def on_export_report(self) -> str | None:
        if self.table is None:
            return None
        rows = []
        # Subclasses that use ItemsTable/ActionTable keep their raw row
        # dicts on self._row_data for export purposes.
        row_data = getattr(self, "_row_data", [])
        for r in row_data:
            rows.append({"name": r.get("name", ""), "files": r.get("files", "—"),
                         "size": r.get("size", "—"), "risk": r.get("risk", "LOW")})
        total_files = sum(int(str(r.get("files", 0)).replace(",", "") or 0) for r in row_data if str(r.get("files", "")).replace(",", "").isdigit())
        path = report_store.export_html_report(self.__class__.__name__, rows, total_files, "—")
        return path
