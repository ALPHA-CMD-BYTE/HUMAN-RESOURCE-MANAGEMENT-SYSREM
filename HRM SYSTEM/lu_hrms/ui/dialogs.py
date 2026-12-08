"""Validated data-entry dialogs for LU-HRMS."""
from __future__ import annotations

import shutil
import uuid
from datetime import date
from pathlib import Path

from PySide6.QtCore import Qt, QDate, QTime
from PySide6.QtGui import QPixmap, QImageReader
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QTimeEdit,
    QLabel, QLineEdit, QMessageBox, QPushButton, QDoubleSpinBox, QTextEdit,
    QVBoxLayout, QWidget, QFrame, QSpinBox
)

from ..paths import app_data_dir


class BaseDialog(QDialog):
    def __init__(self, title: str, parent=None, width: int = 520):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(width)
        self.setModal(True)
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(22, 20, 22, 20)
        self.root.setSpacing(14)
        title_label = QLabel(title)
        title_label.setStyleSheet("font-size:17pt;font-weight:750;color:#ffffff;")
        self.root.addWidget(title_label)
        self.form = QFormLayout()
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        self.form.setHorizontalSpacing(18)
        self.form.setVerticalSpacing(12)
        self.root.addLayout(self.form)
        self.buttons = QHBoxLayout()
        self.buttons.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        self.buttons.addWidget(cancel)
        self.save_button = QPushButton("Save changes")
        self.save_button.setObjectName("primaryButton")
        self.save_button.clicked.connect(self.accept)
        self.buttons.addWidget(self.save_button)
        self.root.addLayout(self.buttons)

    def add_field(self, label: str, widget: QWidget) -> None:
        self.form.addRow(label, widget)


class EmployeeDialog(BaseDialog):
    def __init__(self, departments: list[dict], positions: list[dict], existing: dict | None = None, parent=None):
        super().__init__("Edit employee" if existing else "Add employee", parent, 620)
        self.existing = existing or {}
        self.photo_path = self.existing.get("photo_path", "")
        self.staff_no = QLineEdit(self.existing.get("staff_no", ""))
        self.first_name = QLineEdit(self.existing.get("first_name", ""))
        self.last_name = QLineEdit(self.existing.get("last_name", ""))
        self.email = QLineEdit(self.existing.get("email", ""))
        self.phone = QLineEdit(self.existing.get("phone", ""))
        self.employment = QComboBox(); self.employment.addItems(["Full-time", "Part-time", "Contract", "Temporary", "Visiting"])
        self.employment.setCurrentText(self.existing.get("employment_type", "Full-time"))
        self.department = QComboBox(); self.department.addItem("Unassigned", None)
        for d in departments: self.department.addItem(d["name"], d["id"])
        if self.existing.get("department_id"):
            index = self.department.findData(self.existing["department_id"])
            if index >= 0: self.department.setCurrentIndex(index)
        self.position = QComboBox()
        self._position_specs = positions
        self.department.currentIndexChanged.connect(lambda _index: self._refresh_positions())
        self._refresh_positions(self.existing.get("position_id"))
        self.start_date = QDateEdit(); self.start_date.setCalendarPopup(True); self.start_date.setDisplayFormat("yyyy-MM-dd")
        d = self.existing.get("start_date", date.today())
        self.start_date.setDate(QDate(d.year, d.month, d.day) if isinstance(d, date) else QDate.currentDate())
        self.status = QComboBox(); self.status.addItems(["Active", "Inactive", "On leave"])
        self.status.setCurrentText(self.existing.get("status", "Active"))
        self.photo_preview = QLabel("No photograph selected")
        self.photo_preview.setFixedSize(70, 70); self.photo_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.photo_preview.setStyleSheet("background:rgba(255,255,255,16);border:1px solid rgba(200,225,255,65);border-radius:35px;color:#adc5df;")
        if self.photo_path and Path(self.photo_path).exists(): self._show_photo(self.photo_path)
        photo_btn = QPushButton("Choose photograph")
        photo_btn.clicked.connect(self.choose_photo)
        photo_row = QHBoxLayout(); photo_row.addWidget(self.photo_preview); photo_row.addWidget(photo_btn); photo_row.addStretch()
        photo_wrap = QWidget(); photo_wrap.setLayout(photo_row)
        for label, widget in [("Staff number *", self.staff_no), ("First name *", self.first_name),
                              ("Last name *", self.last_name), ("Work email *", self.email),
                              ("Phone", self.phone), ("Employment type", self.employment),
                              ("Department", self.department), ("Position", self.position),
                              ("Start date *", self.start_date), ("Employment status", self.status),
                              ("Profile photograph", photo_wrap)]: self.add_field(label, widget)

    def _refresh_positions(self, selected_id: int | None = None):
        department_id = self.department.currentData()
        self.position.blockSignals(True)
        self.position.clear(); self.position.addItem("Unassigned", None)
        matching = [p for p in self._position_specs if p.get("department_id") == department_id]
        for item in matching:
            self.position.addItem(item["title"], item["id"])
        if selected_id is not None:
            index = self.position.findData(selected_id)
            if index >= 0: self.position.setCurrentIndex(index)
        self.position.blockSignals(False)

    def _show_photo(self, path: str):
        pix = QPixmap(path)
        if not pix.isNull(): self.photo_preview.setPixmap(pix.scaled(66, 66, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation))

    def choose_photo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select employee photograph", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if not path: return
        file = Path(path)
        if file.stat().st_size > 5 * 1024 * 1024:
            QMessageBox.warning(self, "Photograph too large", "Please choose an image no larger than 5 MB.")
            return
        reader = QImageReader(path)
        if not reader.canRead():
            QMessageBox.warning(self, "Invalid image", "The selected file is not a supported image.")
            return
        image = reader.read()
        if image.isNull() or image.width() > 6000 or image.height() > 6000:
            QMessageBox.warning(self, "Invalid image dimensions", "The image could not be read or is larger than 6000 × 6000 pixels.")
            return
        ext = file.suffix.lower()
        target = app_data_dir() / "photos" / f"employee_{uuid.uuid4().hex}{ext}"
        shutil.copy2(path, target)
        self.photo_path = str(target)
        self._show_photo(self.photo_path)

    def payload(self) -> dict:
        return {"staff_no": self.staff_no.text().strip(), "first_name": self.first_name.text().strip(),
                "last_name": self.last_name.text().strip(), "email": self.email.text().strip(),
                "phone": self.phone.text().strip(), "employment_type": self.employment.currentText(),
                "department_id": self.department.currentData(), "position_id": self.position.currentData(),
                "start_date": self.start_date.date().toString("yyyy-MM-dd"),
                "status": self.status.currentText(), "photo_path": self.photo_path}


class DepartmentDialog(BaseDialog):
    def __init__(self, parent=None):
        super().__init__("Add department", parent, 500)
        self.code = QLineEdit(); self.name = QLineEdit(); self.description = QTextEdit(); self.description.setFixedHeight(90)
        self.add_field("Department code *", self.code); self.add_field("Department name *", self.name); self.add_field("Description", self.description)


class PositionDialog(BaseDialog):
    def __init__(self, departments: list[dict], parent=None):
        super().__init__("Add job position", parent, 500)
        self.title = QLineEdit(); self.department = QComboBox(); self.department.addItem("Unassigned", None)
        for d in departments: self.department.addItem(d["name"], d["id"])
        self.add_field("Position title *", self.title); self.add_field("Department", self.department)


class EmployeePickerDialog(BaseDialog):
    def __init__(self, employees: list[dict], title: str = "Select employee", parent=None):
        super().__init__(title, parent, 500)
        self.employee = QComboBox()
        for e in employees:
            self.employee.addItem(f"{e['staff_no']} - {e['full_name']}", e["id"])
        self.add_field("Employee", self.employee)


class AttendanceCorrectionDialog(BaseDialog):
    def __init__(self, record: dict, parent=None):
        super().__init__("Correct attendance record", parent, 520)
        self.check_in = QTimeEdit(); self.check_in.setDisplayFormat("HH:mm")
        self.check_out = QTimeEdit(); self.check_out.setDisplayFormat("HH:mm")
        if record.get("check_in"):
            self.check_in.setTime(QTime(record["check_in"].hour, record["check_in"].minute))
        else:
            self.check_in.setTime(QTime(8, 0))
        if record.get("check_out"):
            self.check_out.setTime(QTime(record["check_out"].hour, record["check_out"].minute))
        else:
            self.check_out.setTime(QTime(17, 0))
        self.status = QComboBox(); self.status.addItems(["Present", "Late", "Absent", "Half-day", "Excused"])
        self.status.setCurrentText(record.get("status", "Present"))
        self.reason = QTextEdit(); self.reason.setFixedHeight(85)
        self.add_field("Check-in time", self.check_in); self.add_field("Check-out time", self.check_out)
        self.add_field("Attendance status", self.status); self.add_field("Reason for correction *", self.reason)


class ProfileUpdateDialog(BaseDialog):
    def __init__(self, current: dict, parent=None):
        super().__init__("Request profile update", parent, 560)
        self.first_name = QLineEdit(current.get("first_name", ""))
        self.last_name = QLineEdit(current.get("last_name", ""))
        self.email = QLineEdit(current.get("email", ""))
        self.phone = QLineEdit(current.get("phone", ""))
        self.reason = QTextEdit(); self.reason.setFixedHeight(85)
        self.add_field("First name", self.first_name); self.add_field("Last name", self.last_name)
        self.add_field("Work email", self.email); self.add_field("Phone", self.phone)
        self.add_field("Reason for change *", self.reason)

    def payload(self) -> dict[str, str]:
        return {"first_name": self.first_name.text().strip(),
                "last_name": self.last_name.text().strip(),
                "email": self.email.text().strip(), "phone": self.phone.text().strip()}


class ProfileDecisionDialog(BaseDialog):
    def __init__(self, decision: str, parent=None):
        super().__init__(f"{decision} profile update request", parent, 500)
        self.note = QTextEdit(); self.note.setFixedHeight(90)
        self.add_field("HR decision note", self.note)
        self.save_button.setText(f"Confirm {decision.lower()}")


class LeaveDialog(BaseDialog):
    def __init__(self, leave_types: list[dict], employees: list[dict] | None = None, default_employee_id: int | None = None, parent=None):
        super().__init__("New leave application", parent, 560)
        self.employee = QComboBox(); self.employee.setVisible(bool(employees))
        if employees:
            for e in employees: self.employee.addItem(f"{e['staff_no']} - {e['full_name']}", e["id"])
            if default_employee_id:
                i = self.employee.findData(default_employee_id)
                if i >= 0: self.employee.setCurrentIndex(i)
        self.leave_type = QComboBox()
        for x in leave_types: self.leave_type.addItem(f"{x['name']} ({x['allowance']} days/year)", x["id"])
        self.start_date = QDateEdit(QDate.currentDate().addDays(1)); self.start_date.setCalendarPopup(True); self.start_date.setDisplayFormat("yyyy-MM-dd")
        self.end_date = QDateEdit(QDate.currentDate().addDays(1)); self.end_date.setCalendarPopup(True); self.end_date.setDisplayFormat("yyyy-MM-dd")
        self.reason = QTextEdit(); self.reason.setFixedHeight(90)
        if employees: self.add_field("Employee", self.employee)
        self.add_field("Leave type", self.leave_type); self.add_field("Start date", self.start_date)
        self.add_field("End date", self.end_date); self.add_field("Reason / remark", self.reason)


class DecisionDialog(BaseDialog):
    def __init__(self, action: str, parent=None):
        super().__init__(f"{action} leave request", parent, 480)
        self.note = QTextEdit(); self.note.setFixedHeight(100)
        self.add_field("Decision note", self.note)
        self.save_button.setText(f"Confirm {action.lower()}")


class PerformanceDialog(BaseDialog):
    def __init__(self, employees: list[dict], parent=None):
        super().__init__("Record performance review", parent, 560)
        self.employee = QComboBox()
        for e in employees: self.employee.addItem(f"{e['staff_no']} - {e['full_name']}", e["id"])
        self.review_date = QDateEdit(QDate.currentDate()); self.review_date.setCalendarPopup(True); self.review_date.setDisplayFormat("yyyy-MM-dd")
        self.period = QLineEdit("2026 Performance Review")
        self.score = QDoubleSpinBox(); self.score.setRange(1.0, 5.0); self.score.setSingleStep(0.1); self.score.setValue(4.0)
        self.comments = QTextEdit(); self.comments.setFixedHeight(100)
        self.add_field("Employee", self.employee); self.add_field("Review date", self.review_date)
        self.add_field("Review period", self.period); self.add_field("Rating (1-5)", self.score); self.add_field("Comments", self.comments)


class TrainingDialog(BaseDialog):
    def __init__(self, parent=None):
        super().__init__("Create training programme", parent, 560)
        self.title = QLineEdit(); self.provider = QLineEdit()
        self.start_date = QDateEdit(QDate.currentDate()); self.start_date.setCalendarPopup(True); self.start_date.setDisplayFormat("yyyy-MM-dd")
        self.end_date = QDateEdit(QDate.currentDate()); self.end_date.setCalendarPopup(True); self.end_date.setDisplayFormat("yyyy-MM-dd")
        self.description = QTextEdit(); self.description.setFixedHeight(90)
        self.add_field("Training title *", self.title); self.add_field("Provider", self.provider)
        self.add_field("Start date", self.start_date); self.add_field("End date", self.end_date); self.add_field("Description", self.description)


class EnrollDialog(BaseDialog):
    def __init__(self, employees: list[dict], parent=None):
        super().__init__("Register employee for training", parent, 500)
        self.employee = QComboBox()
        for e in employees: self.employee.addItem(f"{e['staff_no']} - {e['full_name']}", e["id"])
        self.add_field("Employee", self.employee)


class UserDialog(BaseDialog):
    def __init__(self, employees: list[dict], parent=None):
        super().__init__("Create user account", parent, 540)
        self.username = QLineEdit(); self.password = QLineEdit(); self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.role = QComboBox(); self.role.addItem("System Administrator", "system_admin")
        self.role.addItem("HR Officer", "hr_officer"); self.role.addItem("Department Manager", "department_manager")
        self.role.addItem("Employee", "employee")
        self.role.addItem("University Management (read-only)", "university_management")
        self.employee = QComboBox(); self.employee.addItem("System account (no employee link)", None)
        for e in employees: self.employee.addItem(f"{e['staff_no']} - {e['full_name']}", e["id"])
        self.add_field("Username *", self.username); self.add_field("Temporary password *", self.password)
        self.add_field("Role", self.role); self.add_field("Link employee", self.employee)


class PasswordDialog(BaseDialog):
    def __init__(self, parent=None):
        super().__init__("Change password", parent, 500)
        self.current = QLineEdit(); self.current.setEchoMode(QLineEdit.EchoMode.Password)
        self.new = QLineEdit(); self.new.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm = QLineEdit(); self.confirm.setEchoMode(QLineEdit.EchoMode.Password)
        self.add_field("Current password", self.current); self.add_field("New password (10+ characters)", self.new); self.add_field("Confirm new password", self.confirm)
