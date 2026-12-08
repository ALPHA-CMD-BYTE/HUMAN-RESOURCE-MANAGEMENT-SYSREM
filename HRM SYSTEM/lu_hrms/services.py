"""Business rules and role enforcement for LU-HRMS."""
from __future__ import annotations

import csv
import json
import shutil
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.exc import IntegrityError

from .database import (
    Attendance, AuditLog, Database, Department, Employee, LeaveApplication, LeaveBalance,
    LeaveType, PerformanceReview, Position, ProfileUpdateRequest, Role, Training,
    TrainingParticipation, User, utc_now,
)
from .security import hash_password, verify_password
from .paths import app_data_dir

ROLES = {
    "system_admin": "System Administrator",
    "hr_officer": "HR Officer",
    "department_manager": "Department Manager",
    "employee": "Employee",
    "university_management": "University Management",
}


@dataclass(frozen=True)
class UserContext:
    id: int
    username: str
    role: str
    role_label: str
    employee_id: int | None
    full_name: str
    department_id: int | None
    must_change_password: bool = False


class PermissionDenied(PermissionError):
    pass


class ValidationError(ValueError):
    pass


def _require(user: UserContext, *roles: str) -> None:
    if user.role not in roles:
        raise PermissionDenied("Your account does not have permission to perform this action.")


def _audit(session, user: UserContext | None, action: str, entity: str, entity_id: Any = "", details: str = "") -> None:
    session.add(AuditLog(actor_user_id=user.id if user else None, action=action,
                         entity_type=entity, entity_id=str(entity_id or ""), details=details))


def _employee_scope(query, user: UserContext):
    if user.role == "department_manager":
        return query.where(Employee.department_id == user.department_id)
    if user.role == "employee":
        return query.where(Employee.id == user.employee_id)
    return query


def _visible_employee(session, user: UserContext, employee_id: int) -> Employee:
    if user.role == "university_management":
        raise PermissionDenied("University Management accounts cannot access individual employee records.")
    employee = session.get(Employee, employee_id)
    if not employee:
        raise ValidationError("Employee record was not found.")
    if user.role == "employee" and employee.id != user.employee_id:
        raise PermissionDenied("You can only access your own employee record.")
    if user.role == "department_manager" and employee.department_id != user.department_id:
        raise PermissionDenied("You can only access employees in your department.")
    return employee


def _validate_department_position(session, department_id: int | None, position_id: int | None) -> None:
    if department_id is not None:
        department = session.get(Department, department_id)
        if not department or not department.active:
            raise ValidationError("Select a valid active department.")
    if position_id is not None:
        position = session.get(Position, position_id)
        if not position or not position.active:
            raise ValidationError("Select a valid active position.")
        if position.department_id != department_id:
            raise ValidationError("The selected job position does not belong to the selected department.")


class HRMSService:
    def __init__(self, db: Database):
        self.db = db

    def authenticate(self, username: str, password: str) -> UserContext:
        username = (username or "").strip()
        with self.db.session_scope() as s:
            account = s.scalar(select(User).where(User.username == username, User.active.is_(True)))
            if not account or not verify_password(password or "", account.password_hash):
                raise ValidationError("The username or password is incorrect.")
            account.last_login_at = utc_now()
            employee = s.get(Employee, account.employee_id) if account.employee_id else None
            context = UserContext(
                id=account.id, username=account.username, role=account.role,
                role_label=ROLES.get(account.role, account.role.replace("_", " ").title()),
                employee_id=account.employee_id,
                full_name=(f"{employee.first_name} {employee.last_name}" if employee else
                           ("University Management" if account.role == "university_management" else "System Administrator")),
                department_id=employee.department_id if employee else None,
                must_change_password=account.must_change_password,
            )
            _audit(s, context, "LOGIN", "User", account.id, f"Successful sign-in: {account.username}")
            return context

    def dashboard_summary(self, user: UserContext) -> dict[str, Any]:
        with self.db.session_scope() as s:
            today = date.today()
            emp_q = _employee_scope(select(Employee).where(Employee.status == "Active"), user)
            total = s.scalar(select(func.count()).select_from(emp_q.subquery())) or 0
            if user.role == "employee":
                present = s.scalar(select(func.count(Attendance.id)).where(
                    Attendance.employee_id == user.employee_id, Attendance.work_date == today,
                    Attendance.check_in.is_not(None))) or 0
                on_leave = 0
                pending = s.scalar(select(func.count(LeaveApplication.id)).where(
                    LeaveApplication.employee_id == user.employee_id, LeaveApplication.status == "Pending")) or 0
            else:
                attend_q = select(Attendance.id).join(Employee).where(
                    Attendance.work_date == today, Attendance.check_in.is_not(None))
                leave_q = select(LeaveApplication.id).join(Employee).where(
                    LeaveApplication.status == "Approved", LeaveApplication.start_date <= today,
                    LeaveApplication.end_date >= today)
                pend_q = select(LeaveApplication.id).join(Employee).where(LeaveApplication.status == "Pending")
                if user.role == "department_manager":
                    attend_q = attend_q.where(Employee.department_id == user.department_id)
                    leave_q = leave_q.where(Employee.department_id == user.department_id)
                    pend_q = pend_q.where(Employee.department_id == user.department_id)
                present = s.scalar(select(func.count()).select_from(attend_q.subquery())) or 0
                on_leave = s.scalar(select(func.count()).select_from(leave_q.subquery())) or 0
                pending = s.scalar(select(func.count()).select_from(pend_q.subquery())) or 0
            depts = s.scalar(select(func.count(Department.id)).where(Department.active.is_(True))) or 0
            recent_q = _employee_scope(select(Employee).where(Employee.status == "Active").order_by(desc(Employee.created_at)).limit(5), user)
            recent = [] if user.role == "university_management" else s.scalars(recent_q).all()
            days = [today - timedelta(days=i) for i in range(6, -1, -1)]
            attendance = []
            for d in days:
                q = select(func.count(Attendance.id)).join(Employee).where(
                    Attendance.work_date == d, Attendance.check_in.is_not(None))
                if user.role == "department_manager":
                    q = q.where(Employee.department_id == user.department_id)
                elif user.role == "employee":
                    q = q.where(Employee.id == user.employee_id)
                attendance.append({"day": d.strftime("%a"), "count": s.scalar(q) or 0})
            return {"total_employees": total, "present_today": present, "on_leave": on_leave,
                    "pending_requests": pending, "departments": depts, "recent": recent,
                    "attendance_week": attendance}

    def list_employees(self, user: UserContext, search: str = "", active_only: bool = True) -> list[dict[str, Any]]:
        _require(user, "system_admin", "hr_officer", "department_manager", "employee")
        with self.db.session_scope() as s:
            q = select(Employee, Department.name, Position.title).outerjoin(
                Department, Employee.department_id == Department.id).outerjoin(
                Position, Employee.position_id == Position.id)
            q = _employee_scope(q, user)
            if active_only:
                q = q.where(Employee.status == "Active")
            search = (search or "").strip()
            if search:
                needle = f"%{search}%"
                q = q.where(or_(Employee.first_name.ilike(needle), Employee.last_name.ilike(needle),
                                Employee.staff_no.ilike(needle), Employee.email.ilike(needle)))
            rows = s.execute(q.order_by(Employee.last_name, Employee.first_name)).all()
            return [{"id": e.id, "staff_no": e.staff_no, "first_name": e.first_name,
                     "last_name": e.last_name, "full_name": f"{e.first_name} {e.last_name}",
                     "email": e.email, "phone": e.phone, "employment_type": e.employment_type,
                     "department_id": e.department_id, "department": d or "Unassigned",
                     "position_id": e.position_id, "position": p or "Unassigned",
                     "start_date": e.start_date, "status": e.status, "photo_path": e.photo_path}
                    for e, d, p in rows]

    def get_employee(self, user: UserContext, employee_id: int) -> dict[str, Any]:
        with self.db.session_scope() as s:
            e = _visible_employee(s, user, employee_id)
            dept = s.get(Department, e.department_id) if e.department_id else None
            pos = s.get(Position, e.position_id) if e.position_id else None
            return {"id": e.id, "staff_no": e.staff_no, "first_name": e.first_name,
                    "last_name": e.last_name, "full_name": f"{e.first_name} {e.last_name}",
                    "email": e.email, "phone": e.phone, "employment_type": e.employment_type,
                    "department_id": e.department_id, "department": dept.name if dept else "Unassigned",
                    "position_id": e.position_id, "position": pos.title if pos else "Unassigned",
                    "start_date": e.start_date, "status": e.status, "photo_path": e.photo_path}

    def create_employee(self, user: UserContext, payload: dict[str, Any]) -> int:
        _require(user, "system_admin", "hr_officer")
        required = ["staff_no", "first_name", "last_name", "email", "start_date"]
        if any(not str(payload.get(k, "")).strip() for k in required):
            raise ValidationError("Complete all required employee fields.")
        try:
            start_date = date.fromisoformat(str(payload["start_date"]))
        except ValueError as exc:
            raise ValidationError("Start date must use YYYY-MM-DD.") from exc
        with self.db.session_scope() as s:
            _validate_department_position(s, payload.get("department_id") or None, payload.get("position_id") or None)
            e = Employee(staff_no=payload["staff_no"].strip().upper(),
                         first_name=payload["first_name"].strip(), last_name=payload["last_name"].strip(),
                         email=payload["email"].strip().lower(), phone=payload.get("phone", "").strip(),
                         employment_type=payload.get("employment_type", "Full-time"),
                         department_id=payload.get("department_id") or None,
                         position_id=payload.get("position_id") or None,
                         start_date=start_date, status=payload.get("status", "Active"),
                         photo_path=payload.get("photo_path", ""))
            s.add(e); s.flush()
            for leave_type in s.scalars(select(LeaveType).where(LeaveType.active.is_(True))).all():
                for balance_year in (date.today().year, date.today().year + 1):
                    s.add(LeaveBalance(employee_id=e.id, leave_type_id=leave_type.id,
                                       leave_year=balance_year, opening_days=leave_type.annual_allowance,
                                       used_days=0.0, remaining_days=float(leave_type.annual_allowance)))
            _audit(s, user, "CREATE", "Employee", e.id, f"Created employee record {e.staff_no}.")
            return e.id

    def update_employee(self, user: UserContext, employee_id: int, payload: dict[str, Any]) -> None:
        _require(user, "system_admin", "hr_officer")
        with self.db.session_scope() as s:
            e = s.get(Employee, employee_id)
            if not e:
                raise ValidationError("Employee record was not found.")
            for key in ("staff_no", "first_name", "last_name", "email", "phone", "employment_type", "department_id", "position_id", "status", "photo_path"):
                if key in payload:
                    setattr(e, key, payload[key])
            if "start_date" in payload:
                e.start_date = date.fromisoformat(str(payload["start_date"]))
            _validate_department_position(s, e.department_id, e.position_id)
            _audit(s, user, "UPDATE", "Employee", e.id, f"Updated employee record {e.staff_no}.")

    def deactivate_employee(self, user: UserContext, employee_id: int) -> None:
        _require(user, "system_admin", "hr_officer")
        with self.db.session_scope() as s:
            e = s.get(Employee, employee_id)
            if not e:
                raise ValidationError("Employee record was not found.")
            e.status = "Inactive"
            for account in s.scalars(select(User).where(User.employee_id == employee_id)):
                account.active = False
            _audit(s, user, "DEACTIVATE", "Employee", e.id, f"Deactivated {e.staff_no} and linked account(s).")

    def list_departments(self, user: UserContext) -> list[dict[str, Any]]:
        _require(user, "system_admin", "hr_officer")
        with self.db.session_scope() as s:
            rows = s.scalars(select(Department).order_by(Department.name)).all()
            return [{"id": x.id, "code": x.code, "name": x.name, "description": x.description,
                     "active": x.active} for x in rows]

    def list_positions(self, user: UserContext, department_id: int | None = None) -> list[dict[str, Any]]:
        _require(user, "system_admin", "hr_officer")
        with self.db.session_scope() as s:
            q = select(Position).where(Position.active.is_(True))
            if department_id:
                q = q.where(Position.department_id == department_id)
            return [{"id": p.id, "title": p.title, "department_id": p.department_id}
                    for p in s.scalars(q.order_by(Position.title)).all()]

    def create_department(self, user: UserContext, code: str, name: str, description: str = "") -> int:
        _require(user, "system_admin", "hr_officer")
        if not code.strip() or not name.strip():
            raise ValidationError("Department code and name are required.")
        with self.db.session_scope() as s:
            d = Department(code=code.strip().upper(), name=name.strip(), description=description.strip())
            s.add(d); s.flush()
            _audit(s, user, "CREATE", "Department", d.id, f"Created department {d.code} - {d.name}.")
            return d.id

    def create_position(self, user: UserContext, title: str, department_id: int | None) -> int:
        _require(user, "system_admin", "hr_officer")
        if not title.strip():
            raise ValidationError("Position title is required.")
        with self.db.session_scope() as s:
            if department_id and not s.get(Department, department_id):
                raise ValidationError("Select a valid department for this position.")
            p = Position(title=title.strip(), department_id=department_id)
            s.add(p); s.flush()
            _audit(s, user, "CREATE", "Position", p.id, f"Created position {p.title}.")
            return p.id

    def record_attendance(self, user: UserContext, employee_id: int | None = None, action: str = "toggle", notes: str = "") -> str:
        _require(user, "system_admin", "hr_officer", "department_manager", "employee")
        employee_id = employee_id or user.employee_id
        if not employee_id:
            raise ValidationError("Choose an employee account or sign in as an employee.")
        today, now = date.today(), datetime.now().time().replace(microsecond=0)
        with self.db.session_scope() as s:
            employee = _visible_employee(s, user, employee_id)
            row = s.scalar(select(Attendance).where(Attendance.employee_id == employee_id,
                                                   Attendance.work_date == today))
            if action == "check_in":
                if row and row.check_in:
                    raise ValidationError("A check-in is already recorded for today.")
                if not row:
                    row = Attendance(employee_id=employee_id, work_date=today, check_in=now,
                                     status="Present", notes=notes, created_by=user.id)
                    s.add(row)
                else:
                    row.check_in = now; row.status = "Present"; row.notes = notes
                result = "Check-in recorded."
            elif action == "check_out":
                if not row or not row.check_in:
                    raise ValidationError("Record check-in before checking out.")
                if row.check_out:
                    raise ValidationError("A check-out is already recorded for today.")
                row.check_out = now; result = "Check-out recorded."
            else:
                if not row or not row.check_in:
                    if not row:
                        row = Attendance(employee_id=employee_id, work_date=today, check_in=now,
                                         status="Present", notes=notes, created_by=user.id)
                        s.add(row)
                    else:
                        row.check_in = now; row.status = "Present"
                    result = "Check-in recorded."
                else:
                    if row.check_out:
                        raise ValidationError("Both check-in and check-out are already recorded today.")
                    row.check_out = now; result = "Check-out recorded."
            _audit(s, user, "ATTENDANCE", "Attendance", row.id if row.id else "new",
                   f"{result} Employee: {employee.staff_no}.")
            return result

    def correct_attendance(self, user: UserContext, attendance_id: int, check_in: str,
                           check_out: str, status: str, reason: str) -> None:
        _require(user, "system_admin", "hr_officer", "department_manager")
        if not reason.strip():
            raise ValidationError("A correction reason is required for the audit trail.")
        try:
            in_time = time.fromisoformat(check_in) if check_in else None
            out_time = time.fromisoformat(check_out) if check_out else None
        except ValueError as exc:
            raise ValidationError("Attendance times must use HH:MM format.") from exc
        if in_time and out_time and out_time < in_time:
            raise ValidationError("Check-out time cannot be earlier than check-in time.")
        if status not in {"Present", "Late", "Absent", "Half-day", "Excused"}:
            raise ValidationError("Select a valid attendance status.")
        with self.db.session_scope() as s:
            record = s.get(Attendance, attendance_id)
            if not record:
                raise ValidationError("Attendance record was not found.")
            employee = _visible_employee(s, user, record.employee_id)
            before = f"in={record.check_in}; out={record.check_out}; status={record.status}"
            record.check_in = in_time; record.check_out = out_time; record.status = status
            record.notes = (record.notes + "\n" if record.notes else "") + f"Correction: {reason.strip()}"
            _audit(s, user, "ATTENDANCE_CORRECTION", "Attendance", record.id,
                   f"Corrected {employee.staff_no}; before [{before}]; after [in={in_time}; out={out_time}; status={status}]. Reason: {reason.strip()}")

    def list_attendance(self, user: UserContext, from_date: date | None = None, to_date: date | None = None) -> list[dict[str, Any]]:
        _require(user, "system_admin", "hr_officer", "department_manager", "employee")
        with self.db.session_scope() as s:
            q = select(Attendance, Employee, Department.name).join(
                Employee, Attendance.employee_id == Employee.id).outerjoin(
                Department, Employee.department_id == Department.id)
            if user.role == "employee":
                q = q.where(Employee.id == user.employee_id)
            elif user.role == "department_manager":
                q = q.where(Employee.department_id == user.department_id)
            if from_date:
                q = q.where(Attendance.work_date >= from_date)
            if to_date:
                q = q.where(Attendance.work_date <= to_date)
            rows = s.execute(q.order_by(desc(Attendance.work_date), Employee.last_name)).all()
            return [{"id": a.id, "employee_id": e.id, "staff_no": e.staff_no,
                     "employee": f"{e.first_name} {e.last_name}", "department": d or "Unassigned",
                     "work_date": a.work_date, "check_in": a.check_in, "check_out": a.check_out,
                     "status": a.status, "notes": a.notes} for a, e, d in rows]

    def list_leave_types(self) -> list[dict[str, Any]]:
        with self.db.session_scope() as s:
            return [{"id": x.id, "name": x.name, "allowance": x.annual_allowance}
                    for x in s.scalars(select(LeaveType).where(LeaveType.active.is_(True)).order_by(LeaveType.name)).all()]

    def list_leave_balances(self, user: UserContext, employee_id: int | None = None,
                            leave_year: int | None = None) -> list[dict[str, Any]]:
        _require(user, "system_admin", "hr_officer", "department_manager", "employee")
        leave_year = leave_year or date.today().year
        with self.db.session_scope() as s:
            q = select(LeaveBalance, Employee, LeaveType).join(
                Employee, LeaveBalance.employee_id == Employee.id).join(
                LeaveType, LeaveBalance.leave_type_id == LeaveType.id).where(
                LeaveBalance.leave_year == leave_year)
            if user.role == "employee":
                q = q.where(Employee.id == user.employee_id)
            elif user.role == "department_manager":
                q = q.where(Employee.department_id == user.department_id)
            if employee_id:
                _visible_employee(s, user, employee_id)
                q = q.where(Employee.id == employee_id)
            rows = s.execute(q.order_by(Employee.last_name, LeaveType.name)).all()
            return [{"id": b.id, "employee_id": e.id, "staff_no": e.staff_no,
                     "employee": f"{e.first_name} {e.last_name}", "leave_type": lt.name,
                     "leave_year": b.leave_year, "opening_days": b.opening_days,
                     "used_days": b.used_days, "remaining_days": b.remaining_days}
                    for b, e, lt in rows]

    def apply_leave(self, user: UserContext, employee_id: int | None, leave_type_id: int,
                    start_date: str | date, end_date: str | date, reason: str) -> int:
        if user.role not in {"system_admin", "hr_officer", "department_manager", "employee"}:
            raise PermissionDenied("You cannot submit leave requests.")
        employee_id = employee_id or user.employee_id
        if not employee_id:
            raise ValidationError("Select an employee for this leave application.")
        try:
            start = start_date if isinstance(start_date, date) else date.fromisoformat(start_date)
            end = end_date if isinstance(end_date, date) else date.fromisoformat(end_date)
        except ValueError as exc:
            raise ValidationError("Leave dates must use YYYY-MM-DD.") from exc
        if end < start:
            raise ValidationError("The leave end date cannot be earlier than the start date.")
        if not reason.strip():
            raise ValidationError("A short reason or remark is required for the leave application.")
        if start < date.today():
            raise ValidationError("Leave applications cannot start in the past.")
        days = (end - start).days + 1
        with self.db.session_scope() as s:
            employee = _visible_employee(s, user, employee_id)
            leave_type = s.get(LeaveType, leave_type_id)
            if not leave_type or not leave_type.active:
                raise ValidationError("Select a valid leave type.")
            overlap = s.scalar(select(LeaveApplication.id).where(
                LeaveApplication.employee_id == employee_id,
                LeaveApplication.status.in_(["Pending", "Approved"]),
                LeaveApplication.start_date <= end,
                LeaveApplication.end_date >= start).limit(1))
            if overlap:
                raise ValidationError("This employee already has a pending or approved request covering these dates.")
            app = LeaveApplication(employee_id=employee.id, leave_type_id=leave_type.id,
                                   start_date=start, end_date=end, days=days, reason=reason.strip())
            s.add(app); s.flush()
            _audit(s, user, "SUBMIT", "LeaveApplication", app.id,
                   f"Submitted {leave_type.name} from {start.isoformat()} to {end.isoformat()}.")
            return app.id

    def list_leave_applications(self, user: UserContext, status: str | None = None) -> list[dict[str, Any]]:
        _require(user, "system_admin", "hr_officer", "department_manager", "employee")
        with self.db.session_scope() as s:
            q = select(LeaveApplication, Employee, LeaveType, Department.name).join(
                Employee, LeaveApplication.employee_id == Employee.id).join(
                LeaveType, LeaveApplication.leave_type_id == LeaveType.id).outerjoin(
                Department, Employee.department_id == Department.id)
            if user.role == "employee":
                q = q.where(LeaveApplication.employee_id == user.employee_id)
            elif user.role == "department_manager":
                q = q.where(Employee.department_id == user.department_id)
            if status and status != "All":
                q = q.where(LeaveApplication.status == status)
            rows = s.execute(q.order_by(desc(LeaveApplication.submitted_at))).all()
            return [{"id": a.id, "employee_id": e.id, "employee": f"{e.first_name} {e.last_name}",
                     "staff_no": e.staff_no, "department": d or "Unassigned", "leave_type": lt.name,
                     "start_date": a.start_date, "end_date": a.end_date, "days": a.days,
                     "reason": a.reason, "status": a.status, "submitted_at": a.submitted_at,
                     "decision_note": a.decision_note} for a, e, lt, d in rows]

    def decide_leave(self, user: UserContext, application_id: int, decision: str, note: str = "") -> None:
        _require(user, "system_admin", "hr_officer", "department_manager")
        if decision not in {"Approved", "Rejected"}:
            raise ValidationError("Decision must be Approved or Rejected.")
        with self.db.session_scope() as s:
            app = s.get(LeaveApplication, application_id)
            if not app:
                raise ValidationError("Leave application was not found.")
            employee = _visible_employee(s, user, app.employee_id)
            if app.status != "Pending":
                raise ValidationError("Only pending leave requests can be decided.")
            if decision == "Approved":
                leave_type = s.get(LeaveType, app.leave_type_id)
                allowance = float(leave_type.annual_allowance if leave_type else 0)
                year_chunks = []
                cursor = app.start_date
                while cursor <= app.end_date:
                    year_end = min(app.end_date, date(cursor.year, 12, 31))
                    chunk_days = (year_end - cursor).days + 1
                    balance = s.scalar(select(LeaveBalance).where(
                        LeaveBalance.employee_id == app.employee_id,
                        LeaveBalance.leave_type_id == app.leave_type_id,
                        LeaveBalance.leave_year == cursor.year))
                    if not balance:
                        balance = LeaveBalance(employee_id=app.employee_id, leave_type_id=app.leave_type_id,
                                               leave_year=cursor.year, opening_days=allowance,
                                               used_days=0.0, remaining_days=allowance)
                        s.add(balance); s.flush()
                    if balance.remaining_days < chunk_days:
                        raise ValidationError(
                            f"Insufficient {leave_type.name if leave_type else 'leave'} balance for {cursor.year}. "
                            f"Available: {balance.remaining_days:g}; requested: {chunk_days}."
                        )
                    year_chunks.append((balance, chunk_days))
                    cursor = year_end + timedelta(days=1)
                for balance, chunk_days in year_chunks:
                    balance.used_days += chunk_days
                    balance.remaining_days = max(0.0, balance.opening_days - balance.used_days)
            app.status = decision; app.decided_by = user.id; app.decided_at = utc_now()
            app.decision_note = note.strip()
            _audit(s, user, decision.upper(), "LeaveApplication", app.id,
                   f"{decision} leave request for {employee.staff_no}. {note.strip()}")

    def submit_profile_update_request(self, user: UserContext, payload: dict[str, str], reason: str) -> int:
        _require(user, "employee")
        if not user.employee_id:
            raise ValidationError("This account is not linked to an employee record.")
        if not reason.strip():
            raise ValidationError("A reason for the profile update is required.")
        allowed = {"first_name", "last_name", "email", "phone"}
        requested = {k: str(v).strip() for k, v in payload.items() if k in allowed and str(v).strip()}
        if not requested:
            raise ValidationError("Enter at least one profile field to request changing.")
        if "email" in requested and "@" not in requested["email"]:
            raise ValidationError("Enter a valid work email address.")
        with self.db.session_scope() as s:
            employee = _visible_employee(s, user, user.employee_id)
            current = {"first_name": employee.first_name, "last_name": employee.last_name,
                       "email": employee.email, "phone": employee.phone}
            requested = {k: v for k, v in requested.items() if v != current.get(k, "")}
            if not requested:
                raise ValidationError("The requested information is unchanged from your current profile.")
            pending = s.scalar(select(ProfileUpdateRequest.id).where(
                ProfileUpdateRequest.employee_id == employee.id, ProfileUpdateRequest.status == "Pending").limit(1))
            if pending:
                raise ValidationError("You already have a pending profile update request. Wait for HR to review it.")
            req = ProfileUpdateRequest(employee_id=employee.id, requested_by_user_id=user.id,
                                       requested_data=json.dumps(requested, ensure_ascii=False), reason=reason.strip())
            s.add(req); s.flush()
            _audit(s, user, "SUBMIT", "ProfileUpdateRequest", req.id,
                   f"Submitted profile update request for {employee.staff_no}; fields: {', '.join(requested)}.")
            return req.id

    def list_profile_update_requests(self, user: UserContext, status: str | None = None) -> list[dict[str, Any]]:
        _require(user, "system_admin", "hr_officer", "department_manager", "employee")
        with self.db.session_scope() as s:
            q = select(ProfileUpdateRequest, Employee).join(
                Employee, ProfileUpdateRequest.employee_id == Employee.id)
            if user.role == "employee":
                q = q.where(Employee.id == user.employee_id)
            elif user.role == "department_manager":
                q = q.where(Employee.department_id == user.department_id)
            if status and status != "All": q = q.where(ProfileUpdateRequest.status == status)
            rows = s.execute(q.order_by(desc(ProfileUpdateRequest.submitted_at))).all()
            result = []
            for req, emp in rows:
                try: changes = json.loads(req.requested_data)
                except (TypeError, json.JSONDecodeError): changes = {}
                result.append({"id": req.id, "employee_id": emp.id, "staff_no": emp.staff_no,
                    "employee": f"{emp.first_name} {emp.last_name}", "changes": changes,
                    "reason": req.reason, "status": req.status, "submitted_at": req.submitted_at,
                    "decision_note": req.decision_note})
            return result

    def decide_profile_update_request(self, user: UserContext, request_id: int,
                                      decision: str, note: str = "") -> None:
        _require(user, "system_admin", "hr_officer")
        if decision not in {"Approved", "Rejected"}:
            raise ValidationError("Decision must be Approved or Rejected.")
        with self.db.session_scope() as s:
            req = s.get(ProfileUpdateRequest, request_id)
            if not req: raise ValidationError("Profile update request was not found.")
            if req.status != "Pending": raise ValidationError("Only pending profile requests can be decided.")
            employee = s.get(Employee, req.employee_id)
            try: changes = json.loads(req.requested_data)
            except (TypeError, json.JSONDecodeError): raise ValidationError("The saved profile request data is invalid.")
            allowed = {"first_name", "last_name", "email", "phone"}
            if decision == "Approved":
                if not changes or any(k not in allowed for k in changes):
                    raise ValidationError("The request contains unsupported fields.")
                if "email" in changes:
                    duplicate = s.scalar(select(Employee.id).where(
                        func.lower(Employee.email) == changes["email"].lower(), Employee.id != employee.id).limit(1))
                    if duplicate: raise ValidationError("The requested work email is already assigned to another employee.")
                for key, value in changes.items(): setattr(employee, key, value)
            req.status = decision; req.reviewed_by_user_id = user.id
            req.reviewed_at = utc_now(); req.decision_note = note.strip()
            _audit(s, user, decision.upper(), "ProfileUpdateRequest", req.id,
                   f"{decision} profile update for {employee.staff_no}. Fields: {', '.join(changes)}. {note.strip()}")

    def list_reviews(self, user: UserContext) -> list[dict[str, Any]]:
        _require(user, "system_admin", "hr_officer", "department_manager", "employee")
        with self.db.session_scope() as s:
            q = select(PerformanceReview, Employee).join(Employee)
            if user.role == "employee": q = q.where(Employee.id == user.employee_id)
            elif user.role == "department_manager": q = q.where(Employee.department_id == user.department_id)
            rows = s.execute(q.order_by(desc(PerformanceReview.review_date))).all()
            return [{"id": r.id, "employee_id": e.id, "employee": f"{e.first_name} {e.last_name}",
                     "staff_no": e.staff_no, "review_date": r.review_date, "period": r.period,
                     "score": r.score, "comments": r.comments} for r, e in rows]

    def add_review(self, user: UserContext, employee_id: int, review_date: str, period: str,
                   score: float, comments: str) -> int:
        _require(user, "system_admin", "hr_officer", "department_manager")
        if score < 1 or score > 5:
            raise ValidationError("Review score must be between 1 and 5.")
        try: review_day = date.fromisoformat(review_date)
        except ValueError as exc: raise ValidationError("Review date must use YYYY-MM-DD.") from exc
        with self.db.session_scope() as s:
            employee = _visible_employee(s, user, employee_id)
            r = PerformanceReview(employee_id=employee.id, reviewer_id=user.id, review_date=review_day,
                                  period=period.strip(), score=score, comments=comments.strip())
            s.add(r); s.flush()
            _audit(s, user, "CREATE", "PerformanceReview", r.id, f"Created review for {employee.staff_no}.")
            return r.id

    def list_trainings(self, user: UserContext) -> list[dict[str, Any]]:
        _require(user, "system_admin", "hr_officer", "department_manager", "employee")
        with self.db.session_scope() as s:
            rows = s.execute(select(Training, TrainingParticipation, Employee).outerjoin(
                TrainingParticipation, Training.id == TrainingParticipation.training_id).outerjoin(
                Employee, TrainingParticipation.employee_id == Employee.id).order_by(desc(Training.start_date))).all()
            if user.role == "employee":
                rows = [x for x in rows if x[1] and x[1].employee_id == user.employee_id]
            elif user.role == "department_manager":
                rows = [x for x in rows if x[2] and x[2].department_id == user.department_id]
            grouped: dict[int, dict[str, Any]] = {}
            for t, part, e in rows:
                grouped.setdefault(t.id, {"id": t.id, "title": t.title, "provider": t.provider,
                                          "start_date": t.start_date, "end_date": t.end_date,
                                          "description": t.description, "participants": []})
                if part and e:
                    grouped[t.id]["participants"].append({"employee_id": e.id,
                        "employee": f"{e.first_name} {e.last_name}", "status": part.status})
            return list(grouped.values())

    def create_training(self, user: UserContext, title: str, provider: str,
                        start_date: str, end_date: str, description: str) -> int:
        _require(user, "system_admin", "hr_officer")
        try: start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
        except ValueError as exc: raise ValidationError("Training dates must use YYYY-MM-DD.") from exc
        if end < start: raise ValidationError("Training end date cannot be earlier than start date.")
        if not title.strip(): raise ValidationError("Training title is required.")
        with self.db.session_scope() as s:
            t = Training(title=title.strip(), provider=provider.strip(), start_date=start,
                         end_date=end, description=description.strip(), created_by=user.id)
            s.add(t); s.flush()
            _audit(s, user, "CREATE", "Training", t.id, f"Created training: {t.title}.")
            return t.id

    def enroll_training(self, user: UserContext, training_id: int, employee_id: int) -> None:
        _require(user, "system_admin", "hr_officer", "department_manager")
        with self.db.session_scope() as s:
            employee = _visible_employee(s, user, employee_id)
            training = s.get(Training, training_id)
            if not training: raise ValidationError("Training record was not found.")
            existing = s.scalar(select(TrainingParticipation.id).where(
                TrainingParticipation.training_id == training_id,
                TrainingParticipation.employee_id == employee_id))
            if existing: raise ValidationError("Employee is already registered for this training.")
            s.add(TrainingParticipation(training_id=training_id, employee_id=employee_id, status="Registered"))
            _audit(s, user, "ENROL", "TrainingParticipation", f"{training_id}:{employee_id}",
                   f"Enrolled {employee.staff_no} in {training.title}.")

    def list_users(self, user: UserContext) -> list[dict[str, Any]]:
        _require(user, "system_admin")
        with self.db.session_scope() as s:
            rows = s.execute(select(User, Employee).outerjoin(Employee, User.employee_id == Employee.id).order_by(User.username)).all()
            return [{"id": u.id, "username": u.username, "role": ROLES.get(u.role, u.role),
                     "role_key": u.role, "employee_id": u.employee_id,
                     "employee": f"{e.first_name} {e.last_name}" if e else "System account",
                     "active": u.active, "must_change_password": u.must_change_password}
                    for u, e in rows]

    def create_user(self, user: UserContext, username: str, password: str, role: str,
                    employee_id: int | None = None) -> int:
        _require(user, "system_admin")
        if role not in ROLES: raise ValidationError("Select a valid role.")
        if not username.strip(): raise ValidationError("Username is required.")
        if len(password) < 10: raise ValidationError("Temporary password must contain at least 10 characters.")
        with self.db.session_scope() as s:
            if s.scalar(select(User.id).where(func.lower(User.username) == username.strip().lower())):
                raise ValidationError("That username is already in use.")
            if employee_id:
                if not s.get(Employee, employee_id):
                    raise ValidationError("Select a valid employee to link to this account.")
                if s.scalar(select(User.id).where(User.employee_id == employee_id)):
                    raise ValidationError("This employee already has a linked user account.")
            role_record = s.scalar(select(Role).where(Role.role_key == role))
            if not role_record:
                raise ValidationError("The selected role is not configured in the database.")
            if role == "university_management" and employee_id is not None:
                raise ValidationError("University Management report accounts must not be linked to an individual employee record.")
            u = User(username=username.strip(), password_hash=hash_password(password), role_id=role_record.id,
                     employee_id=employee_id, must_change_password=True)
            s.add(u); s.flush()
            _audit(s, user, "CREATE", "User", u.id, f"Created account {u.username} with role {role}.")
            return u.id

    def change_password(self, user: UserContext, current: str, new_password: str) -> None:
        if len(new_password) < 10: raise ValidationError("New password must contain at least 10 characters.")
        with self.db.session_scope() as s:
            u = s.get(User, user.id)
            if not u or not verify_password(current, u.password_hash):
                raise ValidationError("Current password is incorrect.")
            u.password_hash = hash_password(new_password); u.must_change_password = False
            _audit(s, user, "PASSWORD_CHANGE", "User", u.id, "Password changed by account owner.")

    def audit_logs(self, user: UserContext, limit: int = 250) -> list[dict[str, Any]]:
        _require(user, "system_admin", "hr_officer")
        with self.db.session_scope() as s:
            q = select(AuditLog, User.username).outerjoin(User, AuditLog.actor_user_id == User.id).order_by(desc(AuditLog.created_at)).limit(limit)
            rows = s.execute(q).all()
            return [{"id": a.id, "date": a.created_at, "user": name or "System",
                     "action": a.action, "entity": a.entity_type, "entity_id": a.entity_id,
                     "details": a.details} for a, name in rows]

    def export_csv(self, user: UserContext, report_type: str, target: str | Path) -> int:
        report_type = report_type.lower()
        if user.role == "university_management":
            if report_type != "summary":
                raise PermissionDenied("University Management accounts can export aggregate workforce summaries only.")
            summary = self.dashboard_summary(user)
            rows = [{"report_date": date.today().isoformat(),
                     "active_employees": summary["total_employees"],
                     "present_today": summary["present_today"],
                     "employees_on_leave": summary["on_leave"],
                     "pending_leave_requests": summary["pending_requests"],
                     "active_units": summary["departments"]}]
            fields = list(rows[0].keys())
        elif report_type == "employees":
            rows = self.list_employees(user, active_only=False)
            fields = ["staff_no", "first_name", "last_name", "email", "phone", "employment_type", "department", "position", "start_date", "status"]
        elif report_type == "attendance":
            rows = self.list_attendance(user)
            fields = ["staff_no", "employee", "department", "work_date", "check_in", "check_out", "status", "notes"]
        elif report_type == "leave":
            rows = self.list_leave_applications(user)
            fields = ["staff_no", "employee", "department", "leave_type", "start_date", "end_date", "days", "status", "reason", "decision_note"]
        elif report_type == "performance":
            rows = self.list_reviews(user)
            fields = ["staff_no", "employee", "review_date", "period", "score", "comments"]
        else:
            raise ValidationError("Unsupported report type.")
        target = Path(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow({k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in row.items()})
        return len(rows)

    def backup_database(self, user: UserContext, target: str | Path) -> Path:
        _require(user, "system_admin", "hr_officer")
        target = Path(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        source = Path(self.db.engine.url.database)
        if not source.exists(): raise ValidationError("Database file does not exist yet.")
        if source.resolve() == target.resolve():
            raise ValidationError("The backup destination must be different from the active database file.")
        self.db.engine.dispose()
        with sqlite3.connect(source) as src, sqlite3.connect(target) as dst:
            src.backup(dst)
        with self.db.session_scope() as s:
            _audit(s, user, "BACKUP", "Database", target.name, f"Database backup created: {target.name}.")
        return target

    def restore_database(self, user: UserContext, source_path: str | Path) -> None:
        _require(user, "system_admin")
        source = Path(source_path)
        if not source.exists() or source.suffix.lower() not in {".db", ".sqlite", ".sqlite3"}:
            raise ValidationError("Select a valid LU-HRMS SQLite backup file.")
        target = Path(self.db.engine.url.database)
        if source.resolve() == target.resolve():
            raise ValidationError("Choose a backup file different from the active database.")
        self.db.engine.dispose()
        safety_copy = target.with_name(target.stem + "_pre_restore" + target.suffix)
        if target.exists() and source.resolve() != safety_copy.resolve():
            with sqlite3.connect(target) as current, sqlite3.connect(safety_copy) as safe:
                current.backup(safe)
        with sqlite3.connect(source) as backup, sqlite3.connect(target) as current:
            backup.backup(current)
        self.db.engine.dispose()
        with self.db.session_scope() as s:
            _audit(s, user, "RESTORE", "Database", source.name, f"Database restored from {source.name}; prior database preserved as {safety_copy.name}.")
