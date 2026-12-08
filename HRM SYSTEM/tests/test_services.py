from datetime import date, timedelta

import pytest
from sqlalchemy import select

from lu_hrms.database import Database, Employee
from lu_hrms.services import HRMSService, PermissionDenied, ValidationError


@pytest.fixture()
def service(tmp_path):
    db_path = tmp_path / "test_hrms.db"
    db = Database(f"sqlite:///{db_path.as_posix()}")
    db.create_schema()
    db.seed_demo_data()
    yield HRMSService(db)
    db.dispose()


def test_seeded_accounts_authenticate_and_force_password_change(service):
    user = service.authenticate("admin", "AdminDemo!2026")
    assert user.role == "system_admin"
    assert user.must_change_password is True
    assert service.authenticate("hr.officer", "HrDemo!2026").role == "hr_officer"
    assert service.authenticate("manager", "ManagerDemo!2026").role == "department_manager"
    assert service.authenticate("employee", "EmployeeDemo!2026").employee_id is not None


def test_employee_cannot_view_another_employee(service):
    employee = service.authenticate("employee", "EmployeeDemo!2026")
    with pytest.raises(PermissionDenied):
        service.get_employee(employee, 4)


def test_employee_cannot_create_staff_record(service):
    employee = service.authenticate("employee", "EmployeeDemo!2026")
    with pytest.raises(PermissionDenied):
        service.create_employee(employee, {
            "staff_no": "LU-900", "first_name": "Test", "last_name": "Person",
            "email": "test.person@luhrms.demo", "start_date": date.today().isoformat()
        })


def test_hr_can_create_employee_and_manager_scope_is_limited(service):
    hr = service.authenticate("hr.officer", "HrDemo!2026")
    new_id = service.create_employee(hr, {
        "staff_no": "LU-901", "first_name": "Demo", "last_name": "Staff",
        "email": "demo.staff@luhrms.demo", "start_date": date.today().isoformat(),
        "department_id": 1, "status": "Active"
    })
    assert any(row["id"] == new_id for row in service.list_employees(hr))
    manager = service.authenticate("manager", "ManagerDemo!2026")
    manager_rows = service.list_employees(manager)
    assert all(row["department"] == "Information Technology" for row in manager_rows)
    assert all(row["id"] != new_id for row in manager_rows)


def test_attendance_checkin_checkout_and_duplicate_validation(service):
    hr = service.authenticate("hr.officer", "HrDemo!2026")
    rows = service.list_employees(hr)
    target = next(row for row in rows if row["staff_no"] == "LU-008")
    assert service.record_attendance(hr, target["id"], "check_in") == "Check-in recorded."
    assert service.record_attendance(hr, target["id"], "check_out") == "Check-out recorded."
    with pytest.raises(ValidationError):
        service.record_attendance(hr, target["id"], "check_out")


def test_leave_application_and_approval(service):
    employee = service.authenticate("employee", "EmployeeDemo!2026")
    hr = service.authenticate("hr.officer", "HrDemo!2026")
    leave_type = service.list_leave_types()[0]
    start = date.today() + timedelta(days=30)
    request_id = service.apply_leave(employee, None, leave_type["id"], start,
                                     start + timedelta(days=1), "Family commitment")
    request = next(row for row in service.list_leave_applications(employee) if row["id"] == request_id)
    assert request["status"] == "Pending"
    service.decide_leave(hr, request_id, "Approved", "Approved for demonstration")
    request = next(row for row in service.list_leave_applications(employee) if row["id"] == request_id)
    assert request["status"] == "Approved"


def test_employee_cannot_approve_leave(service):
    employee = service.authenticate("employee", "EmployeeDemo!2026")
    pending = service.list_leave_applications(employee, "Pending")
    if not pending:
        leave_type = service.list_leave_types()[0]
        start = date.today() + timedelta(days=40)
        service.apply_leave(employee, None, leave_type["id"], start, start, "Test")
        pending = service.list_leave_applications(employee, "Pending")
    with pytest.raises(PermissionDenied):
        service.decide_leave(employee, pending[0]["id"], "Approved")


def test_performance_training_reports_and_audit(service, tmp_path):
    hr = service.authenticate("hr.officer", "HrDemo!2026")
    employee = next(row for row in service.list_employees(hr) if row["staff_no"] == "LU-008")
    service.add_review(hr, employee["id"], date.today().isoformat(), "Mid-year", 4.5, "Good progress")
    training_id = service.create_training(hr, "Report Writing", "LU Demo", date.today().isoformat(),
                                          (date.today() + timedelta(days=1)).isoformat(), "Demo programme")
    service.enroll_training(hr, training_id, employee["id"])
    assert any(row["title"] == "Report Writing" for row in service.list_trainings(hr))
    out = tmp_path / "employees.csv"
    assert service.export_csv(hr, "employees", out) >= 8
    assert "staff_no" in out.read_text(encoding="utf-8-sig")
    assert any(row["action"] == "CREATE" for row in service.audit_logs(hr))


def test_admin_user_management_and_password_change(service):
    admin = service.authenticate("admin", "AdminDemo!2026")
    service.create_user(admin, "new.user", "TempPassword!2026", "employee", None)
    rows = service.list_users(admin)
    assert any(row["username"] == "new.user" for row in rows)
    service.change_password(admin, "AdminDemo!2026", "NewSecurePassword!2026")
    assert service.authenticate("admin", "NewSecurePassword!2026").must_change_password is False


def test_backup_and_restore(service, tmp_path):
    admin = service.authenticate("admin", "AdminDemo!2026")
    backup = tmp_path / "backup.db"
    service.backup_database(admin, backup)
    assert backup.exists() and backup.stat().st_size > 0
    original_count = len(service.list_employees(admin))
    service.deactivate_employee(admin, 8)
    assert len(service.list_employees(admin)) == original_count - 1
    service.restore_database(admin, backup)
    assert len(service.list_employees(admin)) == original_count


def test_attendance_correction_requires_reason_and_is_audited(service):
    hr = service.authenticate("hr.officer", "HrDemo!2026")
    rows = service.list_attendance(hr)
    attendance_id = rows[0]["id"]
    with pytest.raises(ValidationError):
        service.correct_attendance(hr, attendance_id, "08:15", "17:00", "Late", "")
    service.correct_attendance(hr, attendance_id, "08:15", "17:00", "Late", "Approved correction after timesheet review")
    updated = next(row for row in service.list_attendance(hr) if row["id"] == attendance_id)
    assert updated["status"] == "Late"
    assert updated["check_in"].strftime("%H:%M") == "08:15"
    assert any(row["action"] == "ATTENDANCE_CORRECTION" for row in service.audit_logs(hr))


def test_leave_approval_updates_annual_balance(service):
    employee = service.authenticate("employee", "EmployeeDemo!2026")
    hr = service.authenticate("hr.officer", "HrDemo!2026")
    annual = next(row for row in service.list_leave_types() if row["name"] == "Annual Leave")
    start = date.today() + timedelta(days=60)
    before = next(row for row in service.list_leave_balances(employee) if row["leave_type"] == "Annual Leave")
    request_id = service.apply_leave(employee, None, annual["id"], start,
                                     start + timedelta(days=2), "Annual leave test")
    service.decide_leave(hr, request_id, "Approved", "Approved")
    after = next(row for row in service.list_leave_balances(employee, leave_year=start.year) if row["leave_type"] == "Annual Leave")
    assert after["used_days"] == before["used_days"] + 3
    assert after["remaining_days"] == before["remaining_days"] - 3


def test_employee_profile_update_request_requires_hr_decision(service):
    employee = service.authenticate("employee", "EmployeeDemo!2026")
    hr = service.authenticate("hr.officer", "HrDemo!2026")
    current = service.get_employee(employee, employee.employee_id)
    request_id = service.submit_profile_update_request(
        employee,
        {"first_name": current["first_name"], "last_name": current["last_name"],
         "email": current["email"], "phone": "0769999999"},
        "My contact number has changed.")
    requests = service.list_profile_update_requests(hr)
    request = next(row for row in requests if row["id"] == request_id)
    assert request["status"] == "Pending"
    service.decide_profile_update_request(hr, request_id, "Approved", "Contact detail verified for demo.")
    updated = service.get_employee(employee, employee.employee_id)
    assert updated["phone"] == "0769999999"


def test_university_management_is_aggregate_read_only(service, tmp_path):
    management = service.authenticate("management", "ManagementDemo!2026")
    assert management.role == "university_management"
    summary = service.dashboard_summary(management)
    assert summary["total_employees"] == 8
    assert summary["recent"] == []
    with pytest.raises(PermissionDenied):
        service.list_employees(management)
    with pytest.raises(PermissionDenied):
        service.get_employee(management, 1)
    with pytest.raises(PermissionDenied):
        service.list_attendance(management)
    with pytest.raises(PermissionDenied):
        service.list_leave_applications(management)
    report = tmp_path / "management_summary.csv"
    assert service.export_csv(management, "summary", report) == 1
    assert "active_employees" in report.read_text(encoding="utf-8-sig")
    with pytest.raises(PermissionDenied):
        service.export_csv(management, "employees", tmp_path / "restricted.csv")
