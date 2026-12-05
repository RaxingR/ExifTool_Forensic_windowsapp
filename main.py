"""EXIFTOOL FORENSIC STUDIO - entry point."""
import os
import sys

from core.logging_setup import log_path, setup_logging


def main() -> int:
    log = setup_logging()
    log.info("Starting ExifTool Forensic Studio")
    if os.name == "nt":
        try:  # own taskbar identity / icon
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("RaxedOntto.ExifToolForensicStudio")
        except Exception:  # noqa: BLE001
            pass

    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication, QMessageBox

    from app_info import APP_NAME, APP_VERSION, ORG_NAME
    from core.paths import resource_path
    from ui import theme
    from ui.app_state import AppState
    from ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName(ORG_NAME)
    icon_path = resource_path("assets", "icons", "app.ico")
    if icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))
    app.setFont(theme.base_font())

    def excepthook(exc_type, exc, tb):
        log.critical("Unhandled exception", exc_info=(exc_type, exc, tb))
        try:
            QMessageBox.critical(None, APP_NAME, f"An unexpected error occurred:\n\n{exc_type.__name__}: {exc}\n\n"
                                 f"Details were written to:\n{log_path()}")
        except Exception:  # noqa: BLE001
            pass

    sys.excepthook = excepthook

    state = AppState()
    theme.apply_theme(app, state.settings.get("theme") or "dark")
    win = MainWindow(state)
    win.show()

    def startup():
        status = state.refresh_engine()
        if not status.found:
            win.go("settings")
            QMessageBox.warning(win, "ExifTool not found",
                                f"{status.message}\n\nSet the path to exiftool.exe on the Settings page.")
            return
        args = [a for a in sys.argv[1:] if os.path.isfile(a)]
        if args:
            state.load_file(args[0])
            win.go("explorer")

    QTimer.singleShot(60, startup)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
