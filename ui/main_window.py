"""
ui/main_window.py
==================
Frameless top-level window (Qt.FramelessWindowHint) that assembles:
  TopBar (drag-to-move, custom min/max/close)
  Sidebar (page navigation)
  Center: QStackedWidget of scrollable pages
  Right: QStackedWidget of per-page contextual panels
  StatusBar (bottom)

There is no native Windows title bar anywhere in this window — TopBar
supplies 100% of the top chrome and implements its own drag-to-move logic,
forwarded here via the drag_moved signal.
"""

from PySide6.QtCore import Qt, QPoint
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QStackedWidget,
    QScrollArea,
    QApplication,
)

import app_config
from ui import theme
from ui.topbar import TopBar
from ui.sidebar import Sidebar
from ui.statusbar import StatusBar

from ui.pages.dashboard import DashboardPage
from ui.pages.quick_clean import QuickCleanPage
from ui.pages.advanced_clean import AdvancedCleanPage
from ui.pages.expert_clean import ExpertCleanPage
from ui.pages.privacy import PrivacyPage
from ui.pages.browsers import BrowsersPage
from ui.pages.maintenance import MaintenancePage
from ui.pages.storage import StoragePage
from ui.pages.settings import SettingsPage
from ui.pages.about import AboutPage


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("Root")
        self.setWindowTitle(app_config.WINDOW_TITLE)
        self.setWindowFlag(Qt.FramelessWindowHint)
        self.resize(1536, 1010)
        self.setMinimumSize(1180, 720)

        self._is_maximized = False
        self._normal_geometry = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ---- Top bar ----
        self.topbar = TopBar(self)
        self.topbar.drag_moved.connect(self._on_drag)
        self.topbar.minimize_clicked.connect(self.showMinimized)
        self.topbar.maximize_clicked.connect(self._toggle_maximize)
        self.topbar.close_clicked.connect(self.close)
        self.topbar.action_triggered.connect(self._on_toolbar_action)
        self.topbar.settings_clicked.connect(lambda: self._go_to("settings"))
        outer.addWidget(self.topbar)

        # ---- Middle row: sidebar | content | right panel ----
        middle = QHBoxLayout()
        middle.setContentsMargins(0, 0, 0, 0)
        middle.setSpacing(0)

        self.sidebar = Sidebar(self)
        self.sidebar.page_changed.connect(self._go_to)
        middle.addWidget(self.sidebar)

        self.content_stack = QStackedWidget()
        self.content_stack.setObjectName("ContentArea")
        middle.addWidget(self.content_stack, 1)

        self.right_stack = QStackedWidget()
        self.right_stack.setObjectName("RightPanel")
        self.right_stack.setFixedWidth(theme.RIGHT_PANEL_WIDTH)
        middle.addWidget(self.right_stack)

        middle_widget = QWidget()
        middle_widget.setLayout(middle)
        outer.addWidget(middle_widget, 1)

        # ---- Status bar ----
        self.statusbar = StatusBar(self)
        outer.addWidget(self.statusbar)

        self._pages: dict[str, QWidget] = {}
        self._build_pages()
        self._go_to("dashboard")

    # ------------------------------------------------------------------
    def _build_pages(self):
        page_classes = {
            "dashboard": DashboardPage,
            "quick_clean": QuickCleanPage,
            "advanced_clean": AdvancedCleanPage,
            "expert_clean": ExpertCleanPage,
            "privacy": PrivacyPage,
            "browsers": BrowsersPage,
            "maintenance": MaintenancePage,
            "storage": StoragePage,
            "settings": SettingsPage,
            "about": AboutPage,
        }
        for key, cls in page_classes.items():
            page = cls(status_bar=self.statusbar)
            self._pages[key] = page

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            self.content_stack.addWidget(scroll)

            right = page.right_panel_widget
            if right is None:
                right = QWidget()
            right_scroll = QScrollArea()
            right_scroll.setWidgetResizable(True)
            right_scroll.setWidget(right)
            self.right_stack.addWidget(right_scroll)

    def _go_to(self, key: str):
        if key not in self._pages:
            return
        index = list(self._pages.keys()).index(key)
        self.content_stack.setCurrentIndex(index)
        self.right_stack.setCurrentIndex(index)
        self.sidebar.set_active(key)

    def _current_page(self):
        idx = self.content_stack.currentIndex()
        return list(self._pages.values())[idx]

    # ------------------------------------------------------------------
    def _on_toolbar_action(self, key: str):
        page = self._current_page()
        if key == "scan":
            page.on_scan()
        elif key == "clean":
            page.on_clean()
        elif key == "stop":
            page.on_stop()
        elif key == "refresh":
            page.on_refresh()
        elif key == "select_all":
            page.on_select_all()
        elif key == "deselect_all":
            page.on_deselect_all()
        elif key == "export_report":
            page.on_export_report()

    # ------------------------------------------------------------------
    def _on_drag(self, delta: QPoint):
        self.move(self.pos() + delta)

    def _toggle_maximize(self):
        # Deliberately NOT using showMaximized()/showNormal(): on a
        # Qt.FramelessWindowHint window, Qt's built-in maximize/restore
        # window-state transition is a known source of exactly the
        # symptom in Problem 3 (cards hidden/overlapping after Maximize
        # or Restore Down) — child widgets don't reliably get a proper
        # relayout pass on that particular transition on Windows. Plain
        # setGeometry() calls do NOT have this problem; every resize goes
        # through the normal resizeEvent -> layout -> repaint pipeline.
        if self._is_maximized:
            if self._normal_geometry:
                self.setGeometry(self._normal_geometry)
            self._is_maximized = False
        else:
            screen = self.screen() or QApplication.primaryScreen()
            self._normal_geometry = self.geometry()
            self.setGeometry(screen.availableGeometry())
            self._is_maximized = True
        self.topbar.set_maximized(self._is_maximized)
        # Force one extra layout pass immediately — belt-and-suspenders
        # against any single-frame stale-geometry flash during the jump.
        self.updateGeometry()
        for page in self._pages.values():
            page.updateGeometry()
