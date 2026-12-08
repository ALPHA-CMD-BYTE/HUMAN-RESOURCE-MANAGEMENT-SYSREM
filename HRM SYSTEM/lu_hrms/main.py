"""Application entry point for LU-HRMS."""
from __future__ import annotations

import sys
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtGui import QIcon

from .database import Database
from .services import HRMSService
from .paths import resource_path
from .ui.login_window import LoginWindow
from .ui.main_window import MainWindow
from .ui.theme import apply_theme


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("LU-HRMS")
    app.setOrganizationName("Limkokwing University - Academic Project")
    app.setWindowIcon(QIcon(str(resource_path("assets/LU_HRMS.ico"))))
    apply_theme(app)
    try:
        db = Database()
        db.create_schema()
        db.seed_demo_data()
        service = HRMSService(db)
    except Exception as exc:
        QMessageBox.critical(None, "LU-HRMS could not start", f"The application could not initialise its local database.\n\n{exc}")
        return 1
    login = LoginWindow(service)
    if login.exec() != LoginWindow.DialogCode.Accepted or not login.user:
        db.dispose()
        return 0
    window = MainWindow(service, login.user)
    window.show()
    result = app.exec()
    db.dispose()
    return result


if __name__ == "__main__":
    raise SystemExit(main())
