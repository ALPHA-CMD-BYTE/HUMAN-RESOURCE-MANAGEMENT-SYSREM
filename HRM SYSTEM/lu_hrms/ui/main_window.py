"""Main LU-HRMS desktop interface."""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QFileDialog, QFrame, QGridLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox,
    QPushButton, QSizePolicy, QStackedWidget, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget, QSplitter, QSpacerItem
)

from ..paths import app_data_dir
from ..services import HRMSService, UserContext, PermissionDenied, ValidationError, ROLES
from .dialogs import (
    DepartmentDialog, EmployeeDialog, LeaveDialog, DecisionDialog, PerformanceDialog,
    TrainingDialog, EnrollDialog, UserDialog, PasswordDialog, PositionDialog,
    EmployeePickerDialog, AttendanceCorrectionDialog, ProfileUpdateDialog, ProfileDecisionDialog
)
from .widgets import GlassCard, StatCard, AvatarLabel, MiniBarChart


NAV = {
    "system_admin": [
        ("dashboard", "⌂", "Overview"), ("employees", "◉", "People directory"),
        ("departments", "▦", "Departments & positions"), ("attendance", "◷", "Attendance"),
        ("leave", "▤", "Leave requests"), ("performance", "◇", "Performance"),
        ("training", "✧", "Training"), ("profile_requests", "↗", "Profile requests"),
        ("reports", "▥", "Reports & analytics"), ("users", "♙", "User access"),
        ("audit", "≡", "Audit history"), ("settings", "⚙", "Settings & backup"),
    ],
    "hr_officer": [
        ("dashboard", "⌂", "Overview"), ("employees", "◉", "People directory"),
        ("departments", "▦", "Departments & positions"), ("attendance", "◷", "Attendance"),
        ("leave", "▤", "Leave requests"), ("performance", "◇", "Performance"),
        ("training", "✧", "Training"), ("profile_requests", "↗", "Profile requests"),
        ("reports", "▥", "Reports & analytics"), ("audit", "≡", "Audit history"),
        ("settings", "⚙", "Settings & backup"),
    ],
    "department_manager": [
        ("dashboard", "⌂", "Overview"), ("employees", "◉", "My department"),
        ("attendance", "◷", "Attendance"), ("leave", "▤", "Leave requests"),
        ("performance", "◇", "Performance"), ("training", "✧", "Training"),
        ("reports", "▥", "Reports"), ("settings", "⚙", "Settings"),
    ],
    "employee": [
        ("dashboard", "⌂", "Overview"), ("profile", "◉", "My profile"),
        ("attendance", "◷", "My attendance"), ("leave", "▤", "My leave"),
        ("performance", "◇", "My reviews"), ("training", "✧", "My training"),
        ("profile_requests", "↗", "Profile update requests"), ("settings", "⚙", "Settings"),
    ],
    "university_management": [
        ("dashboard", "⌂", "Overview"), ("reports", "▥", "Workforce reports"),
        ("settings", "⚙", "Settings"),
    ],
}


class MainWindow(QMainWindow):
    def __init__(self, service: HRMSService, user: UserContext):
        super().__init__()
        self.service = service
        self.user = user
        self.current_page = "dashboard"
        self.pages: dict[str, QWidget] = {}
        self.setWindowTitle("LU-HRMS | Limkokwing University")
        self.resize(1500, 940)
        self.setMinimumSize(1160, 760)
        self._build_shell()
        self.show_page("dashboard")

    def _build_shell(self):
        root = QWidget(); root.setObjectName("appRoot")
        outer = QHBoxLayout(root); outer.setContentsMargins(14, 14, 14, 14); outer.setSpacing(14)
        self.sidebar = QFrame(); self.sidebar.setObjectName("sidebar"); self.sidebar.setFixedWidth(228)
        side = QVBoxLayout(self.sidebar); side.setContentsMargins(14, 18, 14, 14); side.setSpacing(9)
        brand_row = QHBoxLayout()
        logo = QLabel("LU"); logo.setAlignment(Qt.AlignmentFlag.AlignCenter); logo.setFixedSize(42, 42)
        logo.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #73b4f1,stop:1 #586fe0);border-radius:14px;font-size:15pt;font-weight:900;color:white;")
        brand_text = QVBoxLayout(); b1 = QLabel("LU-HRMS"); b1.setObjectName("brandTitle"); b2 = QLabel("PEOPLE • CULTURE • OPERATIONS"); b2.setObjectName("brandSub")
        brand_text.addWidget(b1); brand_text.addWidget(b2); brand_row.addWidget(logo); brand_row.addLayout(brand_text); side.addLayout(brand_row)
        side.addSpacing(15)
        section = QLabel("WORKSPACE"); section.setStyleSheet("color:#809bb9;font-size:8pt;font-weight:700;letter-spacing:2px;padding-left:6px;")
        side.addWidget(section)
        self.nav_buttons = {}
        for key, icon, label in NAV.get(self.user.role, NAV["employee"]):
            btn = QPushButton(f"{icon}   {label}"); btn.setObjectName("navButton"); btn.setCheckable(True)
            btn.clicked.connect(lambda checked=False, k=key: self.show_page(k))
            self.nav_buttons[key] = btn; side.addWidget(btn)
        side.addStretch(1)
        account = QFrame(); account.setObjectName("softCard")
        ar = QHBoxLayout(account); ar.setContentsMargins(10, 9, 10, 9)
        av = AvatarLabel(self.user.full_name, size=38)
        tx = QVBoxLayout(); name = QLabel(self.user.full_name); name.setStyleSheet("font-weight:700;color:#fff;")
        role = QLabel(self.user.role_label); role.setStyleSheet("font-size:8pt;color:#9fb8d5;")
        tx.addWidget(name); tx.addWidget(role); ar.addWidget(av); ar.addLayout(tx); side.addWidget(account)
        outer.addWidget(self.sidebar)
        right = QVBoxLayout(); right.setSpacing(12)
        self.topbar = QFrame(); self.topbar.setObjectName("topbar")
        top = QHBoxLayout(self.topbar); top.setContentsMargins(20, 12, 18, 12)
        self.breadcrumb = QLabel(f"{datetime.now().strftime('%A, %d %B %Y').upper()}  •  LIMKOKWING UNIVERSITY")
        self.breadcrumb.setStyleSheet("color:#9fb8d5;font-size:8pt;letter-spacing:1px;")
        top.addWidget(self.breadcrumb); top.addStretch(1)
        user_chip = QLabel(f"●  {self.user.full_name}   |   {self.user.role_label}"); user_chip.setObjectName("roleChip"); top.addWidget(user_chip)
        logout = QPushButton("Sign out"); logout.clicked.connect(self.sign_out); top.addWidget(logout)
        right.addWidget(self.topbar)
        self.stack = QStackedWidget(); right.addWidget(self.stack, 1)
        status = QLabel("LU-HRMS  •  Local demonstration environment  •  Fictional sample data")
        status.setStyleSheet("color:#7f9bb9;font-size:8pt;padding:4px 8px;")
        right.addWidget(status)
        outer.addLayout(right, 1)
        self.setCentralWidget(root)

    def _header(self, title: str, subtitle: str, action_text: str | None = None, action=None) -> tuple[QWidget, QPushButton | None]:
        wrap = QWidget(); row = QHBoxLayout(wrap); row.setContentsMargins(0, 0, 0, 8)
        col = QVBoxLayout(); t = QLabel(title); t.setObjectName("pageTitle"); s = QLabel(subtitle); s.setObjectName("pageSubtitle")
        col.addWidget(t); col.addWidget(s); row.addLayout(col); row.addStretch(1)
        button = None
        if action_text:
            button = QPushButton(action_text); button.setObjectName("primaryButton")
            if action: button.clicked.connect(action)
            row.addWidget(button, 0, Qt.AlignmentFlag.AlignBottom)
        return wrap, button

    def _base_page(self, title: str, subtitle: str, action_text=None, action=None):
        page = QWidget(); layout = QVBoxLayout(page); layout.setContentsMargins(12, 12, 12, 12); layout.setSpacing(14)
        header, button = self._header(title, subtitle, action_text, action); layout.addWidget(header)
        return page, layout, button

    def show_page(self, key: str):
        self.current_page = key
        for k, btn in self.nav_buttons.items(): btn.setChecked(k == key)
        old = self.pages.get(key)
        if old:
            idx = self.stack.indexOf(old)
            if idx >= 0: self.stack.removeWidget(old); old.deleteLater()
        page = self._make_page(key)
        self.pages[key] = page; self.stack.addWidget(page); self.stack.setCurrentWidget(page)

    def _make_page(self, key: str) -> QWidget:
        creators = {
            "dashboard": self._dashboard_page, "employees": self._employees_page,
            "profile": self._profile_page, "departments": self._departments_page,
            "attendance": self._attendance_page, "leave": self._leave_page,
            "performance": self._performance_page, "training": self._training_page,
            "profile_requests": self._profile_requests_page,
            "reports": self._reports_page, "users": self._users_page,
            "audit": self._audit_page, "settings": self._settings_page,
        }
        return creators.get(key, self._dashboard_page)()

    def _make_table(self, headers: list[str], rows: list[list], parent=None, row_height: int = 48) -> QTableWidget:
        table = QTableWidget(len(rows), len(headers), parent)
        table.setHorizontalHeaderLabels(headers); table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.horizontalHeader().setMinimumHeight(38)
        table.setMinimumHeight(260)
        for ri, row in enumerate(rows):
            table.setRowHeight(ri, row_height)
            for ci, value in enumerate(row):
                item = QTableWidgetItem("" if value is None else str(value))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if ci == 0 and isinstance(value, tuple):
                    item.setText(str(value[0])); item.setData(Qt.ItemDataRole.UserRole, value[1])
                table.setItem(ri, ci, item)
        return table

    def _dashboard_page(self):
        summary = self.service.dashboard_summary(self.user)
        hour = datetime.now().hour
        greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
        page, layout, _ = self._base_page(greeting + ", " + (self.user.full_name.split()[0] or "there"),
            "Here is your workforce overview for today. Values are calculated from the local demonstration database.")
        cards = QGridLayout(); cards.setSpacing(12)
        stats = [
            StatCard("ACTIVE EMPLOYEES", summary["total_employees"], "Across permitted units", "#79bdf6"),
            StatCard("PRESENT TODAY", summary["present_today"], "Recorded check-ins today", "#4ed4b3"),
            StatCard("CURRENTLY ON LEAVE", summary["on_leave"], "Approved leave covering today", "#aa9df4"),
            StatCard("PENDING REQUESTS", summary["pending_requests"], "Leave requests awaiting review", "#f2b36c"),
        ]
        for i, card in enumerate(stats): cards.addWidget(card, 0, i)
        layout.addLayout(cards)
        mid = QHBoxLayout(); mid.setSpacing(13)
        chart_card = GlassCard(); cl = QVBoxLayout(chart_card); cl.setContentsMargins(18, 16, 18, 14)
        title = QLabel("Attendance activity"); title.setObjectName("sectionTitle")
        sub = QLabel("Daily check-ins over the last seven days"); sub.setObjectName("muted")
        cl.addWidget(title); cl.addWidget(sub)
        self.chart = MiniBarChart(summary["attendance_week"]); cl.addWidget(self.chart)
        leave_card = GlassCard(); ll = QVBoxLayout(leave_card); ll.setContentsMargins(18, 16, 18, 14)
        lt = QLabel("Leave requests to review"); lt.setObjectName("sectionTitle"); ll.addWidget(lt)
        pending = [] if self.user.role == "university_management" else self.service.list_leave_applications(self.user, "Pending")[:4]
        if pending:
            for item in pending:
                row = QHBoxLayout(); initials = AvatarLabel(item["employee"], size=34)
                text = QVBoxLayout(); nm = QLabel(item["employee"]); nm.setStyleSheet("font-weight:700")
                detail = QLabel(f"{item['leave_type']}  •  {item['days']} day(s)"); detail.setStyleSheet("font-size:8pt;color:#9fb8d5")
                text.addWidget(nm); text.addWidget(detail); row.addWidget(initials); row.addLayout(text); row.addStretch(1)
                badge = QLabel("PENDING"); badge.setStyleSheet("background:rgba(238,179,108,35);color:#ffd59c;border-radius:8px;padding:5px 8px;font-size:8pt;")
                row.addWidget(badge); ll.addLayout(row)
        else:
            empty_text = ("Individual leave requests are restricted for this role."
                          if self.user.role == "university_management" else "You have no pending leave requests.")
            empty = QLabel(empty_text); empty.setObjectName("muted"); ll.addWidget(empty)
        ll.addStretch(1)
        mid.addWidget(chart_card, 3); mid.addWidget(leave_card, 2); layout.addLayout(mid)
        bottom = QHBoxLayout(); recent_card = GlassCard(); rl = QVBoxLayout(recent_card); rl.setContentsMargins(18, 15, 18, 16)
        rt = QLabel("Recently added employees"); rt.setObjectName("sectionTitle"); rl.addWidget(rt)
        recent_row = QHBoxLayout()
        for emp in summary["recent"][:5]:
            mini = QVBoxLayout(); avatar = AvatarLabel(f"{emp.first_name} {emp.last_name}", emp.photo_path, 48)
            nm = QLabel(f"{emp.first_name} {emp.last_name}"); nm.setStyleSheet("font-size:8pt;font-weight:700")
            no = QLabel(emp.staff_no); no.setStyleSheet("font-size:8pt;color:#90a9c6")
            mini.addWidget(avatar, 0, Qt.AlignmentFlag.AlignHCenter); mini.addWidget(nm, 0, Qt.AlignmentFlag.AlignHCenter); mini.addWidget(no, 0, Qt.AlignmentFlag.AlignHCenter)
            recent_row.addLayout(mini)
        if not summary["recent"]:
            privacy_note = QLabel("Individual staff details are not displayed in this role.")
            privacy_note.setObjectName("muted"); recent_row.addWidget(privacy_note)
        recent_row.addStretch(1); rl.addLayout(recent_row)
        actions_card = GlassCard(); al = QVBoxLayout(actions_card); al.setContentsMargins(18, 15, 18, 16)
        title = QLabel("Quick actions"); title.setObjectName("sectionTitle"); al.addWidget(title)
        action_grid = QGridLayout(); action_grid.setSpacing(8)
        if self.user.role == "university_management":
            quick = [("▥  Workforce reports", "reports")]
        elif self.user.role == "employee":
            quick = [("◷  My attendance", "attendance"), ("▤  My leave", "leave"),
                     ("↗  Profile requests", "profile_requests"), ("▥  My reviews", "performance")]
        else:
            quick = [("＋  Add employee", "employees"), ("◷  Attendance", "attendance"),
                     ("✓  Review leave", "leave"), ("▥  Reports", "reports")]
        for i, (text, key) in enumerate(quick):
            b = QPushButton(text); b.clicked.connect(lambda _=False, k=key: self.show_page(k))
            action_grid.addWidget(b, i // 2, i % 2)
        al.addLayout(action_grid); bottom.addWidget(recent_card, 3); bottom.addWidget(actions_card, 2); layout.addLayout(bottom)
        return page

    def _employees_page(self):
        subtitle = "Manage staff records, employment details and profile photographs." if self.user.role != "employee" else "Your employee information and employment details."
        add_action = self._add_employee if self.user.role in {"system_admin", "hr_officer"} else None
        page, layout, _ = self._base_page("People directory" if self.user.role != "employee" else "My profile", subtitle,
                                         "＋  Add employee" if add_action else None, add_action)
        toolbar = QHBoxLayout(); search = QLineEdit(); search.setPlaceholderText("Search staff number, name or email…")
        search.setClearButtonEnabled(True); toolbar.addWidget(search, 1)
        edit = QPushButton("Edit selected"); edit.clicked.connect(self._edit_employee)
        deactivate = QPushButton("Deactivate"); deactivate.setObjectName("dangerButton"); deactivate.clicked.connect(self._deactivate_employee)
        if self.user.role in {"system_admin", "hr_officer"}: toolbar.addWidget(edit); toolbar.addWidget(deactivate)
        layout.addLayout(toolbar)
        rows = self.service.list_employees(self.user, active_only=False)
        table = QTableWidget(0, 7); table.setHorizontalHeaderLabels(["STAFF NO.", "EMPLOYEE", "DEPARTMENT", "POSITION", "EMPLOYMENT", "START DATE", "STATUS"])
        table.setAlternatingRowColors(True); table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection); table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.verticalHeader().setVisible(False); table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); table.horizontalHeader().setMinimumHeight(38)
        for row, e in enumerate(rows):
            table.insertRow(row); table.setRowHeight(row, 58)
            vals = [e["staff_no"], e["full_name"], e["department"], e["position"], e["employment_type"], e["start_date"], e["status"]]
            for col, val in enumerate(vals):
                item = QTableWidgetItem(str(val))
                if col == 0: item.setData(Qt.ItemDataRole.UserRole, e["id"])
                if col == 6:
                    item.setForeground(QColor("#69d7b3" if val == "Active" else "#f0b36a"))
                table.setItem(row, col, item)
            table.setCellWidget(row, 1, self._employee_cell(e))
        if self.user.role in {"system_admin", "hr_officer"}:
            table.doubleClicked.connect(lambda _idx: self._edit_employee(table))
        layout.addWidget(table, 1)
        search.textChanged.connect(lambda text: self._filter_table(table, text))
        self.employee_table = table
        return page

    def _employee_cell(self, e: dict) -> QWidget:
        w = QWidget(); row = QHBoxLayout(w); row.setContentsMargins(8, 1, 4, 1); row.setSpacing(9)
        av = AvatarLabel(e["full_name"], e.get("photo_path", ""), 38)
        labels = QVBoxLayout(); name = QLabel(e["full_name"]); name.setStyleSheet("font-weight:700;color:#f4f8ff")
        email = QLabel(e["email"]); email.setStyleSheet("font-size:8pt;color:#91a9c6")
        labels.addWidget(name); labels.addWidget(email); row.addWidget(av); row.addLayout(labels); row.addStretch(1)
        return w

    def _profile_page(self):
        if not self.user.employee_id:
            return self._employees_page()
        emp = self.service.get_employee(self.user, self.user.employee_id)
        page, layout, _ = self._base_page("My profile", "Your personal employment record. Submit a profile update request for HR review.",
                                         "Request profile update", self._request_profile_update)
        card = GlassCard(); row = QHBoxLayout(card); row.setContentsMargins(26, 24, 26, 24)
        avatar = AvatarLabel(emp["full_name"], emp["photo_path"], 112); row.addWidget(avatar, 0, Qt.AlignmentFlag.AlignTop)
        info = QVBoxLayout(); title = QLabel(emp["full_name"]); title.setStyleSheet("font-size:20pt;font-weight:750")
        info.addWidget(title); role = QLabel(f"{emp['position']}  •  {emp['department']}"); role.setStyleSheet("color:#a9c0dc")
        info.addWidget(role); info.addSpacing(12)
        for label, value in [("Staff number", emp["staff_no"]), ("Work email", emp["email"]), ("Phone", emp["phone"]),
                             ("Employment type", emp["employment_type"]), ("Start date", emp["start_date"]), ("Status", emp["status"] )]:
            line = QLabel(f"{label}:  {value}"); line.setStyleSheet("color:#d9e8f9;padding:4px 0")
            info.addWidget(line)
        row.addLayout(info); layout.addWidget(card); layout.addStretch(1); return page

    def _filter_table(self, table: QTableWidget, text: str):
        text = text.lower().strip()
        for r in range(table.rowCount()):
            visible = any(text in (table.item(r, c).text().lower() if table.item(r, c) else "") for c in range(table.columnCount()))
            table.setRowHidden(r, not visible)

    def _selected_id(self, table: QTableWidget | None, col: int = 0) -> int | None:
        if not table or table.currentRow() < 0: return None
        item = table.item(table.currentRow(), col)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _add_employee(self):
        departments = self.service.list_departments(self.user); positions = self.service.list_positions(self.user)
        dialog = EmployeeDialog(departments, positions, parent=self)
        if dialog.exec():
            try:
                self.service.create_employee(self.user, dialog.payload()); self._success("Employee record created."); self.show_page("employees")
            except Exception as exc: self._error(str(exc))

    def _edit_employee(self, table=None):
        table = table or getattr(self, "employee_table", None); emp_id = self._selected_id(table, 0)
        if not emp_id: self._error("Select an employee first."); return
        try:
            emp = self.service.get_employee(self.user, emp_id)
            dialog = EmployeeDialog(self.service.list_departments(self.user), self.service.list_positions(self.user), emp, self)
            if dialog.exec():
                self.service.update_employee(self.user, emp_id, dialog.payload()); self._success("Employee record updated."); self.show_page("employees")
        except Exception as exc: self._error(str(exc))

    def _deactivate_employee(self):
        emp_id = self._selected_id(getattr(self, "employee_table", None), 0)
        if not emp_id: self._error("Select an employee first."); return
        answer = QMessageBox.question(self, "Confirm deactivation", "Deactivate this employee and disable any linked login account? The record will be retained for history.")
        if answer == QMessageBox.StandardButton.Yes:
            try: self.service.deactivate_employee(self.user, emp_id); self._success("Employee deactivated."); self.show_page("employees")
            except Exception as exc: self._error(str(exc))

    def _request_profile_update(self):
        try:
            current = self.service.get_employee(self.user, self.user.employee_id)
            dialog = ProfileUpdateDialog(current, self)
            if dialog.exec():
                self.service.submit_profile_update_request(self.user, dialog.payload(), dialog.reason.toPlainText())
                self._success("Your profile update request has been sent to HR for review.")
                self.show_page("profile_requests")
        except Exception as exc: self._error(str(exc))

    def _profile_requests_page(self):
        can_decide = self.user.role in {"system_admin", "hr_officer"}
        page, layout, _ = self._base_page("Profile update requests",
            "Employees can request corrections to selected personal details. HR reviews and records each decision.")
        rows = self.service.list_profile_update_requests(self.user)
        toolbar = QHBoxLayout(); toolbar.addStretch(1)
        approve = QPushButton("✓  Approve selected"); approve.setObjectName("primaryButton")
        reject = QPushButton("✕  Reject selected"); reject.setObjectName("dangerButton")
        if can_decide: toolbar.addWidget(approve); toolbar.addWidget(reject)
        layout.addLayout(toolbar)
        table = self._make_table(["REQUEST ID", "EMPLOYEE", "REQUESTED CHANGES", "REASON", "SUBMITTED", "STATUS"],
            [[(r["id"], r["id"]), r["employee"], ", ".join(f"{k.replace('_',' ').title()}: {v}" for k,v in r["changes"].items()),
              r["reason"], r["submitted_at"].strftime("%Y-%m-%d %H:%M"), r["status"]] for r in rows])
        self.profile_request_table = table
        if can_decide:
            approve.clicked.connect(lambda: self._decide_profile_request("Approved"))
            reject.clicked.connect(lambda: self._decide_profile_request("Rejected"))
        layout.addWidget(table, 1)
        return page

    def _decide_profile_request(self, decision: str):
        request_id = self._selected_id(getattr(self, "profile_request_table", None), 0)
        if not request_id: self._error("Select a profile update request first."); return
        dialog = ProfileDecisionDialog(decision, self)
        if dialog.exec():
            try:
                self.service.decide_profile_update_request(self.user, request_id, decision, dialog.note.toPlainText())
                self._success(f"Profile update request {decision.lower()}."); self.show_page("profile_requests")
            except Exception as exc: self._error(str(exc))

    def _departments_page(self):
        page, layout, _ = self._base_page("Departments & positions", "Maintain organisational units and the job positions assigned to them.",
                                         "＋  Add department", self._add_department)
        toolbar = QHBoxLayout(); add_pos = QPushButton("＋  Add position"); add_pos.clicked.connect(self._add_position)
        toolbar.addStretch(1); toolbar.addWidget(add_pos); layout.addLayout(toolbar)
        depts = self.service.list_departments(self.user)
        table = self._make_table(["CODE", "DEPARTMENT", "DESCRIPTION", "STATUS"],
            [[d["code"], d["name"], d["description"], "Active" if d["active"] else "Inactive"] for d in depts])
        self.dept_table = table; layout.addWidget(table, 2)
        positions = self.service.list_positions(self.user)
        dept_map = {d["id"]: d["name"] for d in depts}
        pos_table = self._make_table(["POSITION", "DEPARTMENT"], [[p["title"], dept_map.get(p["department_id"], "Unassigned")] for p in positions])
        layout.addWidget(QLabel("Job positions"), 0); layout.addWidget(pos_table, 1)
        return page

    def _add_department(self):
        dialog = DepartmentDialog(self)
        if dialog.exec():
            try: self.service.create_department(self.user, dialog.code.text(), dialog.name.text(), dialog.description.toPlainText()); self._success("Department created."); self.show_page("departments")
            except Exception as exc: self._error(str(exc))

    def _add_position(self):
        dialog = PositionDialog(self.service.list_departments(self.user), self)
        if dialog.exec():
            try: self.service.create_position(self.user, dialog.title.text(), dialog.department.currentData()); self._success("Position created."); self.show_page("departments")
            except Exception as exc: self._error(str(exc))

    def _attendance_page(self):
        page, layout, _ = self._base_page("Attendance management", "Record check-in and check-out events, apply authorised corrections and review attendance history.")
        toolbar = QHBoxLayout()
        if self.user.role == "employee":
            check = QPushButton("◷  Check in / check out"); check.setObjectName("primaryButton"); check.clicked.connect(self._toggle_own_attendance); toolbar.addWidget(check)
        else:
            checkin = QPushButton("＋  Record check-in"); checkin.setObjectName("primaryButton"); checkin.clicked.connect(lambda: self._choose_staff_attendance("check_in")); toolbar.addWidget(checkin)
            checkout = QPushButton("✓  Record check-out"); checkout.clicked.connect(lambda: self._choose_staff_attendance("check_out")); toolbar.addWidget(checkout)
            correction = QPushButton("✎  Correct selected record"); correction.clicked.connect(self._correct_attendance); toolbar.addWidget(correction)
        toolbar.addStretch(1); layout.addLayout(toolbar)
        rows = self.service.list_attendance(self.user)
        table = self._make_table(["STAFF NO.", "EMPLOYEE", "DEPARTMENT", "DATE", "CHECK IN", "CHECK OUT", "STATUS"],
            [[(r["staff_no"], r["id"]), r["employee"], r["department"], r["work_date"],
              r["check_in"].strftime("%H:%M") if r["check_in"] else "—",
              r["check_out"].strftime("%H:%M") if r["check_out"] else "—", r["status"]] for r in rows])
        for i, r in enumerate(rows):
            table.item(i, 0).setData(Qt.ItemDataRole.UserRole + 1, r["employee_id"])
        self.attendance_table = table; self._attendance_cache = {r["id"]: r for r in rows}
        layout.addWidget(table, 1)
        return page

    def _toggle_own_attendance(self):
        try: message = self.service.record_attendance(self.user); self._success(message); self.show_page("attendance")
        except Exception as exc: self._error(str(exc))

    def _choose_staff_attendance(self, action: str):
        employees = self.service.list_employees(self.user, active_only=True)
        if not employees: self._error("No employees are available in your permitted scope."); return
        dialog = EmployeePickerDialog(employees, "Select employee for attendance", self)
        if dialog.exec():
            try:
                message = self.service.record_attendance(self.user, dialog.employee.currentData(), action)
                self._success(message); self.show_page("attendance")
            except Exception as exc: self._error(str(exc))

    def _correct_attendance(self):
        attendance_id = self._selected_id(getattr(self, "attendance_table", None), 0)
        if not attendance_id: self._error("Select an attendance record first."); return
        record = getattr(self, "_attendance_cache", {}).get(attendance_id)
        if not record: self._error("Attendance record could not be loaded."); return
        dialog = AttendanceCorrectionDialog(record, self)
        if dialog.exec():
            try:
                self.service.correct_attendance(self.user, attendance_id,
                    dialog.check_in.time().toString("HH:mm"), dialog.check_out.time().toString("HH:mm"),
                    dialog.status.currentText(), dialog.reason.toPlainText())
                self._success("Attendance correction saved and added to the audit history."); self.show_page("attendance")
            except Exception as exc: self._error(str(exc))

    def _leave_page(self):
        can_decide = self.user.role in {"system_admin", "hr_officer", "department_manager"}
        employees = self.service.list_employees(self.user, active_only=True)
        create = lambda: self._new_leave(employees)
        page, layout, _ = self._base_page("Leave management", "Submit, track and review leave applications.", "＋  New request", create)
        toolbar = QHBoxLayout(); self.leave_filter = QComboBox(); self.leave_filter.addItems(["All", "Pending", "Approved", "Rejected"])
        toolbar.addWidget(QLabel("Status")); toolbar.addWidget(self.leave_filter)
        self.leave_year_filter = QComboBox()
        years = [date.today().year, date.today().year + 1]
        for year in years: self.leave_year_filter.addItem(str(year), year)
        selected_year = getattr(self, "_leave_year", date.today().year)
        year_index = self.leave_year_filter.findData(selected_year)
        if year_index >= 0: self.leave_year_filter.setCurrentIndex(year_index)
        toolbar.addWidget(QLabel("Balance year")); toolbar.addWidget(self.leave_year_filter); toolbar.addStretch(1)
        approve = QPushButton("✓  Approve selected"); approve.setObjectName("primaryButton")
        reject = QPushButton("✕  Reject selected"); reject.setObjectName("dangerButton")
        if can_decide: toolbar.addWidget(approve); toolbar.addWidget(reject)
        layout.addLayout(toolbar)
        status = getattr(self, "_leave_status", "All")
        rows = self.service.list_leave_applications(self.user, status)
        balance_year = getattr(self, "_leave_year", date.today().year)
        balance_rows = self.service.list_leave_balances(self.user, leave_year=balance_year)
        balance_title = QLabel(f"Leave balances  •  {balance_year}"); balance_title.setObjectName("sectionTitle")
        layout.addWidget(balance_title)
        balance_table = self._make_table(["STAFF NO.", "EMPLOYEE", "LEAVE TYPE", "OPENING", "USED", "REMAINING"],
            [[b["staff_no"], b["employee"], b["leave_type"], f"{b['opening_days']:g}",
              f"{b['used_days']:g}", f"{b['remaining_days']:g}"] for b in balance_rows], row_height=36)
        balance_table.setMaximumHeight(185); layout.addWidget(balance_table)
        table = self._make_table(["ID", "EMPLOYEE", "DEPARTMENT", "LEAVE TYPE", "FROM", "TO", "DAYS", "STATUS"],
            [[(r["id"], r["id"]), r["employee"], r["department"], r["leave_type"], r["start_date"], r["end_date"], r["days"], r["status"]] for r in rows])
        # The filter is stateful, not just decorative.
        self.leave_table = table
        self.leave_filter.blockSignals(True); self.leave_filter.setCurrentText(status); self.leave_filter.blockSignals(False)
        self.leave_filter.currentTextChanged.connect(self._change_leave_filter)
        self.leave_year_filter.currentIndexChanged.connect(lambda _i: self._change_leave_year(self.leave_year_filter.currentData()))
        if can_decide:
            approve.clicked.connect(lambda: self._decide_selected_leave("Approved")); reject.clicked.connect(lambda: self._decide_selected_leave("Rejected"))
        layout.addWidget(table, 1)
        return page

    def _change_leave_filter(self, value: str):
        self._leave_status = value; self.show_page("leave")

    def _change_leave_year(self, value: int):
        self._leave_year = int(value)
        self.show_page("leave")

    def _new_leave(self, employees: list[dict]):
        show_emp = self.user.role != "employee"
        dialog = LeaveDialog(self.service.list_leave_types(), employees if show_emp else None,
                             self.user.employee_id, self)
        if dialog.exec():
            try:
                emp_id = dialog.employee.currentData() if show_emp else self.user.employee_id
                self.service.apply_leave(self.user, emp_id, dialog.leave_type.currentData(),
                    dialog.start_date.date().toString("yyyy-MM-dd"), dialog.end_date.date().toString("yyyy-MM-dd"),
                    dialog.reason.toPlainText())
                self._success("Leave application submitted."); self.show_page("leave")
            except Exception as exc: self._error(str(exc))

    def _decide_selected_leave(self, decision: str):
        app_id = self._selected_id(getattr(self, "leave_table", None), 0)
        if not app_id: self._error("Select a leave request first."); return
        dialog = DecisionDialog(decision, self)
        if dialog.exec():
            try: self.service.decide_leave(self.user, app_id, decision, dialog.note.toPlainText()); self._success(f"Leave request {decision.lower()}."); self.show_page("leave")
            except Exception as exc: self._error(str(exc))

    def _performance_page(self):
        can_add = self.user.role in {"system_admin", "hr_officer", "department_manager"}
        employees = self.service.list_employees(self.user, active_only=True)
        page, layout, _ = self._base_page("Performance reviews", "Record structured performance reviews and view permitted review history.",
                                         "＋  Add review" if can_add else None, self._add_review if can_add else None)
        rows = self.service.list_reviews(self.user)
        table = self._make_table(["STAFF NO.", "EMPLOYEE", "REVIEW DATE", "PERIOD", "RATING", "COMMENTS"],
            [[(r["staff_no"], r["employee_id"]), r["employee"], r["review_date"], r["period"], f"{r['score']:.1f} / 5", r["comments"]] for r in rows])
        layout.addWidget(table, 1); return page

    def _add_review(self):
        employees = self.service.list_employees(self.user, active_only=True)
        if not employees: self._error("No employees are available in your permitted scope."); return
        dialog = PerformanceDialog(employees, self)
        if dialog.exec():
            try: self.service.add_review(self.user, dialog.employee.currentData(), dialog.review_date.date().toString("yyyy-MM-dd"),
                    dialog.period.text(), dialog.score.value(), dialog.comments.toPlainText()); self._success("Performance review saved."); self.show_page("performance")
            except Exception as exc: self._error(str(exc))

    def _training_page(self):
        can_manage = self.user.role in {"system_admin", "hr_officer"}
        page, layout, _ = self._base_page("Training & development", "Maintain staff learning programmes and participation records.",
                                         "＋  Create training" if can_manage else None, self._create_training if can_manage else None)
        toolbar = QHBoxLayout(); enroll = QPushButton("＋  Register employee")
        if self.user.role in {"system_admin", "hr_officer", "department_manager"}: enroll.clicked.connect(self._enroll_training); toolbar.addWidget(enroll)
        toolbar.addStretch(1); layout.addLayout(toolbar)
        rows = self.service.list_trainings(self.user)
        table = self._make_table(["PROGRAMME", "PROVIDER", "START", "END", "PARTICIPANTS", "DESCRIPTION"],
            [[(r["title"], r["id"]), r["provider"], r["start_date"], r["end_date"], len(r["participants"]), r["description"]] for r in rows])
        self.training_table = table; layout.addWidget(table, 1); return page

    def _create_training(self):
        dialog = TrainingDialog(self)
        if dialog.exec():
            try: self.service.create_training(self.user, dialog.title.text(), dialog.provider.text(),
                    dialog.start_date.date().toString("yyyy-MM-dd"), dialog.end_date.date().toString("yyyy-MM-dd"),
                    dialog.description.toPlainText()); self._success("Training programme created."); self.show_page("training")
            except Exception as exc: self._error(str(exc))

    def _enroll_training(self):
        training_id = self._selected_id(getattr(self, "training_table", None), 0)
        if not training_id: self._error("Select a training programme first."); return
        employees = self.service.list_employees(self.user, active_only=True)
        if not employees: self._error("No employees are available in your permitted scope."); return
        dialog = EnrollDialog(employees, self)
        if dialog.exec():
            try: self.service.enroll_training(self.user, training_id, dialog.employee.currentData()); self._success("Employee registered for training."); self.show_page("training")
            except Exception as exc: self._error(str(exc))

    def _reports_page(self):
        if self.user.role == "university_management":
            page, layout, _ = self._base_page("Workforce reports",
                "Read-only aggregate workforce indicators. Individual employee records are not exposed to this role.")
            summary = self.service.dashboard_summary(self.user)
            table = self._make_table(["INDICATOR", "CURRENT VALUE"], [
                ["Active employees", summary["total_employees"]],
                ["Recorded check-ins today", summary["present_today"]],
                ["Employees currently on approved leave", summary["on_leave"]],
                ["Pending leave requests", summary["pending_requests"]],
                ["Active organisational units", summary["departments"]],
            ])
            layout.addWidget(table)
            note = QLabel("This view presents aggregate counts only. It does not display staff names, photographs, contact details, leave reasons or individual performance records.")
            note.setObjectName("muted"); note.setWordWrap(True); layout.addWidget(note)
            export = QPushButton("Export aggregate workforce summary  ↓"); export.setObjectName("primaryButton")
            export.clicked.connect(lambda: self._export("summary")); layout.addWidget(export, 0, Qt.AlignmentFlag.AlignLeft)
            layout.addStretch(1); return page
        page, layout, _ = self._base_page("Reports & analytics", "Export role-scoped HR data for analysis and project evidence.")
        intro = GlassCard(); il = QVBoxLayout(intro); il.setContentsMargins(18, 16, 18, 16)
        label = QLabel("Available report exports"); label.setObjectName("sectionTitle"); il.addWidget(label)
        text = QLabel("Exports are generated from the current local database. Records outside your permission scope are not included."); text.setObjectName("muted"); il.addWidget(text)
        layout.addWidget(intro)
        grid = QGridLayout(); grid.setSpacing(12)
        choices = [
            ("People directory", "employees", "Employee details, departments, positions and employment status."),
            ("Attendance register", "attendance", "Daily check-in and check-out history."),
            ("Leave register", "leave", "Leave types, requested dates and approval status."),
            ("Performance reviews", "performance", "Review dates, periods, ratings and comments."),
        ]
        for i, (title, kind, desc) in enumerate(choices):
            card = GlassCard(); box = QVBoxLayout(card); box.setContentsMargins(18, 16, 18, 16)
            t = QLabel(title); t.setObjectName("sectionTitle"); d = QLabel(desc); d.setObjectName("muted"); d.setWordWrap(True)
            b = QPushButton("Export CSV  ↓"); b.setObjectName("primaryButton"); b.clicked.connect(lambda _=False, k=kind: self._export(k))
            box.addWidget(t); box.addWidget(d); box.addStretch(1); box.addWidget(b); grid.addWidget(card, i // 2, i % 2)
        layout.addLayout(grid); layout.addStretch(1); return page

    def _export(self, kind: str):
        path, _ = QFileDialog.getSaveFileName(self, "Save report", str(Path.home() / f"LU_HRMS_{kind}_{date.today().isoformat()}.csv"), "CSV files (*.csv)")
        if not path: return
        if not path.lower().endswith(".csv"): path += ".csv"
        try: count = self.service.export_csv(self.user, kind, path); self._success(f"Exported {count} record(s) to:\n{path}")
        except Exception as exc: self._error(str(exc))

    def _users_page(self):
        page, layout, _ = self._base_page("User access management", "Create accounts and assign one of the four approved access roles.", "＋  Create user", self._create_user)
        rows = self.service.list_users(self.user)
        table = self._make_table(["USERNAME", "ROLE", "LINKED EMPLOYEE", "STATUS", "FIRST LOGIN"],
            [[(r["username"], r["id"]), r["role"], r["employee"], "Active" if r["active"] else "Disabled",
              "Password change required" if r["must_change_password"] else "Ready"] for r in rows])
        layout.addWidget(table, 1); return page

    def _create_user(self):
        dialog = UserDialog(self.service.list_employees(self.user, active_only=True), self)
        if dialog.exec():
            try: self.service.create_user(self.user, dialog.username.text(), dialog.password.text(),
                    dialog.role.currentData(), dialog.employee.currentData()); self._success("User account created. The user must change the temporary password at first sign-in."); self.show_page("users")
            except Exception as exc: self._error(str(exc))

    def _audit_page(self):
        page, layout, _ = self._base_page("Audit history", "A trace of important account, employee, attendance, leave and configuration actions.")
        rows = self.service.audit_logs(self.user)
        table = self._make_table(["DATE / TIME", "USER", "ACTION", "RECORD TYPE", "RECORD ID", "DETAILS"],
            [[r["date"].strftime("%Y-%m-%d %H:%M:%S"), r["user"], r["action"], r["entity"], r["entity_id"], r["details"]] for r in rows])
        layout.addWidget(table, 1); return page

    def _settings_page(self):
        page, layout, _ = self._base_page("Settings & data protection", "Manage your password and the local demonstration database.")
        card = GlassCard(); box = QVBoxLayout(card); box.setContentsMargins(20, 18, 20, 18)
        title = QLabel("Account security"); title.setObjectName("sectionTitle"); box.addWidget(title)
        info = QLabel("Passwords are stored as salted PBKDF2 hashes. Change the demonstration password before using the application with any non-demo records."); info.setObjectName("muted"); info.setWordWrap(True); box.addWidget(info)
        change = QPushButton("Change my password"); change.setObjectName("primaryButton"); change.clicked.connect(self._change_password); box.addWidget(change, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(card)
        if self.user.role in {"system_admin", "hr_officer"}:
            backup = GlassCard(); bl = QVBoxLayout(backup); bl.setContentsMargins(20, 18, 20, 18)
            title = QLabel("Database backup"); title.setObjectName("sectionTitle"); bl.addWidget(title)
            note = QLabel("Create a dated SQLite backup for the academic demonstration. Store backup files in a protected location."); note.setObjectName("muted"); note.setWordWrap(True); bl.addWidget(note)
            b = QPushButton("Create database backup"); b.clicked.connect(self._backup); bl.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
            if self.user.role == "system_admin":
                restore = QPushButton("Restore database backup…"); restore.setObjectName("dangerButton"); restore.clicked.connect(self._restore); bl.addWidget(restore, 0, Qt.AlignmentFlag.AlignLeft)
            layout.addWidget(backup)
        path = QLabel(f"Local data directory: {app_data_dir()}"); path.setWordWrap(True); path.setObjectName("muted"); layout.addWidget(path); layout.addStretch(1); return page

    def _change_password(self):
        dialog = PasswordDialog(self)
        if dialog.exec():
            if dialog.new.text() != dialog.confirm.text(): self._error("New password and confirmation do not match."); return
            try: self.service.change_password(self.user, dialog.current.text(), dialog.new.text()); self._success("Password changed successfully.")
            except Exception as exc: self._error(str(exc))

    def _backup(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save database backup", str(app_data_dir() / "backups" / f"LU_HRMS_backup_{datetime.now().strftime('%Y%m%d_%H%M')}.db"), "SQLite database (*.db)")
        if not path: return
        if not path.lower().endswith(".db"): path += ".db"
        try: self.service.backup_database(self.user, path); self._success(f"Database backup created:\n{path}")
        except Exception as exc: self._error(str(exc))

    def _restore(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select LU-HRMS backup", str(app_data_dir() / "backups"), "SQLite database (*.db *.sqlite *.sqlite3)")
        if not path: return
        answer = QMessageBox.warning(self, "Confirm database restore", "Restoring replaces the current database with the selected backup. This can remove newer records. Continue?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            try: self.service.restore_database(self.user, path); self._success("Database restored. The application will refresh."); self.show_page("dashboard")
            except Exception as exc: self._error(str(exc))

    def _success(self, message: str): QMessageBox.information(self, "LU-HRMS", message)
    def _error(self, message: str): QMessageBox.warning(self, "Please check", message)

    def sign_out(self):
        answer = QMessageBox.question(self, "Sign out", "Are you sure you want to sign out?")
        if answer == QMessageBox.StandardButton.Yes:
            self.close(); QApplication.instance().exit(0)
