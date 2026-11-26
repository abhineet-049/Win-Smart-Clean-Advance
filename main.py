"""
main.py
=======
Application entrypoint.

Requests UAC elevation on launch when run directly with `python main.py`
on Windows (the compiled Nuitka build gets this for free via the
--windows-uac-admin flag baked into build.bat, which embeds the elevation
manifest at the executable level instead).
"""

import sys
import os
import platform

IS_WINDOWS = platform.system() == "Windows"


def _ensure_admin_on_windows():
    """Re-launches the process elevated if not already running as admin.
    No-op on non-Windows platforms and when already elevated."""
    if not IS_WINDOWS:
        return
    if "--elevated" in sys.argv:
        return
    try:
        import ctypes
        if ctypes.windll.shell32.IsUserAnAdmin():
            return
        params = " ".join([f'"{a}"' for a in sys.argv] + ["--elevated"])
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
        sys.exit(0)
    except Exception:
        # If elevation fails/is declined, continue running with standard
        # privileges; protected-path operations will simply report errors.
        pass


def main():
    _ensure_admin_on_windows()

    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QIcon

    import app_config
    from ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName(app_config.PRODUCT_NAME)
    app.setApplicationVersion(app_config.VERSION)
    app.setOrganizationName(app_config.COMPANY)

    qss_path = os.path.join(os.path.dirname(__file__), "resources", "style.qss")
    if os.path.exists(qss_path):
        with open(qss_path, "r", encoding="utf-8") as fh:
            app.setStyleSheet(fh.read())

    icon_path = os.path.join(os.path.dirname(__file__), app_config.ICON_PATH)
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    from services import auth
    if auth.is_protection_enabled() and auth.has_password():
        from PySide6.QtWidgets import QDialog
        from ui.dialogs.password_dialogs import EnterPasswordDialog
        unlock = EnterPasswordDialog()
        if unlock.exec() != QDialog.Accepted:
            sys.exit(0)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
