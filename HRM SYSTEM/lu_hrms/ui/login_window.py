"""Sign-in screen for LU-HRMS."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QPushButton, QVBoxLayout, QWidget
)

from ..services import HRMSService, UserContext
from .dialogs import PasswordDialog


class LoginWindow(QDialog):
    def __init__(self, service: HRMSService, parent=None):
        super().__init__(parent)
        self.service = service
        self.user: UserContext | None = None
        self.setWindowTitle("Sign in | LU-HRMS")
        self.setFixedSize(560, 670)
        self.setModal(True)
        root = QVBoxLayout(self); root.setContentsMargins(26, 24, 26, 24); root.setSpacing(14)
        banner = QFrame(); banner.setObjectName("glassCard")
        b = QVBoxLayout(banner); b.setContentsMargins(28, 26, 28, 24); b.setSpacing(9)
        logo = QLabel("LU"); logo.setAlignment(Qt.AlignmentFlag.AlignCenter); logo.setFixedSize(62, 62)
        logo.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #73b4f1,stop:1 #586fe0);border-radius:20px;font-size:20pt;font-weight:900;color:white;")
        b.addWidget(logo, 0, Qt.AlignmentFlag.AlignHCenter)
        title = QLabel("LU-HRMS"); title.setAlignment(Qt.AlignmentFlag.AlignCenter); title.setStyleSheet("font-size:25pt;font-weight:850;color:#fff;")
        b.addWidget(title)
        sub = QLabel("PEOPLE  •  CULTURE  •  OPERATIONS"); sub.setAlignment(Qt.AlignmentFlag.AlignCenter); sub.setStyleSheet("font-size:8pt;letter-spacing:2px;color:#9fb8d5;")
        b.addWidget(sub)
        b.addSpacing(8)
        heading = QLabel("Welcome back"); heading.setAlignment(Qt.AlignmentFlag.AlignCenter); heading.setStyleSheet("font-size:16pt;font-weight:700;")
        b.addWidget(heading)
        explain = QLabel("Sign in to continue to the Limkokwing University HR workspace."); explain.setWordWrap(True); explain.setAlignment(Qt.AlignmentFlag.AlignCenter); explain.setStyleSheet("color:#a8bfd9;")
        b.addWidget(explain)
        self.username = QLineEdit(); self.username.setPlaceholderText("Username"); self.username.setText("admin")
        self.password = QLineEdit(); self.password.setPlaceholderText("Password"); self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.returnPressed.connect(self._login)
        b.addSpacing(6); b.addWidget(QLabel("USERNAME")); b.addWidget(self.username); b.addWidget(QLabel("PASSWORD")); b.addWidget(self.password)
        self.error = QLabel(""); self.error.setStyleSheet("color:#ffb9c5;font-size:9pt;"); self.error.setWordWrap(True); b.addWidget(self.error)
        login = QPushButton("Sign in  →"); login.setObjectName("primaryButton"); login.setMinimumHeight(44); login.clicked.connect(self._login); b.addWidget(login)
        root.addWidget(banner)
        demo = QLabel(" ")
        demo.setAlignment(Qt.AlignmentFlag.AlignCenter); demo.setWordWrap(True); demo.setStyleSheet("font-size:8pt;color:#8fa9c6;padding:5px;")
        root.addWidget(demo)
        foot = QLabel("Demonstration records are fictional. Change temporary passwords at first sign-in.")
        foot.setAlignment(Qt.AlignmentFlag.AlignCenter); foot.setWordWrap(True); foot.setStyleSheet("font-size:8pt;color:#7894b3;")
        root.addWidget(foot)

    def _login(self):
        try:
            user = self.service.authenticate(self.username.text(), self.password.text())
            if user.must_change_password:
                QMessageBox.information(self, "Password update required", "This is a temporary demonstration password. Set a new password before opening the workspace.")
                dialog = PasswordDialog(self)
                dialog.setWindowTitle("Set your new password")
                dialog.current.setText(self.password.text())
                if dialog.exec() != QDialog.DialogCode.Accepted:
                    self.error.setText("A password change is required before you can continue.")
                    return
                if dialog.new.text() != dialog.confirm.text():
                    self.error.setText("The new password and confirmation do not match.")
                    return
                self.service.change_password(user, dialog.current.text(), dialog.new.text())
                user = self.service.authenticate(self.username.text(), dialog.new.text())
            self.user = user
            self.accept()
        except Exception as exc:
            self.error.setText(str(exc))
            self.password.selectAll(); self.password.setFocus()
