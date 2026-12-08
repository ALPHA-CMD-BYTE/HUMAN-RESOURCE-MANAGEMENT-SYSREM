"""SQLAlchemy schema and database lifecycle for LU-HRMS."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
import shutil
from typing import Iterator

from sqlalchemy import (
    Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, Time,
    UniqueConstraint, create_engine, event, select
)
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

from .paths import app_data_dir, resource_path
from .security import hash_password


def utc_now() -> datetime:
    """Return a naive UTC timestamp compatible with SQLite DateTime columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class Role(Base):
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column("role_id", Integer, primary_key=True)
    role_key: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    role_name: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")


class Department(Base):
    __tablename__ = "org_units"
    id: Mapped[int] = mapped_column("unit_id", Integer, primary_key=True)
    code: Mapped[str] = mapped_column("unit_code", String(30), unique=True, nullable=False)
    name: Mapped[str] = mapped_column("unit_name", String(120), unique=True, nullable=False)
    unit_type: Mapped[str] = mapped_column(String(40), default="Department")
    parent_unit_id: Mapped[int | None] = mapped_column(ForeignKey("org_units.unit_id"))
    description: Mapped[str] = mapped_column(Text, default="")
    active: Mapped[bool] = mapped_column("is_active", Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class Position(Base):
    __tablename__ = "positions"
    id: Mapped[int] = mapped_column("position_id", Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    department_id: Mapped[int | None] = mapped_column("unit_id", ForeignKey("org_units.unit_id"))
    category: Mapped[str] = mapped_column(String(40), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    active: Mapped[bool] = mapped_column("is_active", Boolean, default=True, nullable=False)
    __table_args__ = (UniqueConstraint("title", "unit_id", name="uq_position_title_unit"),)


class Employee(Base):
    __tablename__ = "employees"
    id: Mapped[int] = mapped_column("employee_id", Integer, primary_key=True)
    staff_no: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    first_name: Mapped[str] = mapped_column(String(80), nullable=False)
    last_name: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column("work_email", String(150), unique=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(30), default="")
    employment_type: Mapped[str] = mapped_column("employment_category", String(40), default="Full-time")
    department_id: Mapped[int | None] = mapped_column("unit_id", ForeignKey("org_units.unit_id"))
    position_id: Mapped[int | None] = mapped_column(ForeignKey("positions.position_id"))
    supervisor_id: Mapped[int | None] = mapped_column(ForeignKey("employees.employee_id"))
    start_date: Mapped[date] = mapped_column("hire_date", Date, default=date.today)
    status: Mapped[str] = mapped_column("employment_status", String(30), default="Active")
    photo_path: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, onupdate=utc_now)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column("user_id", Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.role_id"), nullable=False)
    role_record: Mapped[Role] = relationship(lazy="joined")
    employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.employee_id"), unique=True)
    active: Mapped[bool] = mapped_column("is_active", Boolean, default=True, nullable=False)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    last_login_at: Mapped[datetime | None] = mapped_column("last_login", DateTime)

    @property
    def role(self) -> str:
        return self.role_record.role_key if self.role_record else ""


class Attendance(Base):
    __tablename__ = "attendance"
    id: Mapped[int] = mapped_column("attendance_id", Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.employee_id"), nullable=False)
    work_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    check_in: Mapped[time | None] = mapped_column("clock_in", Time)
    check_out: Mapped[time | None] = mapped_column("clock_out", Time)
    status: Mapped[str] = mapped_column(String(30), default="Present")
    notes: Mapped[str] = mapped_column("correction_reason", Text, default="")
    created_by: Mapped[int | None] = mapped_column("recorded_by", ForeignKey("users.user_id"))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, onupdate=utc_now)
    __table_args__ = (UniqueConstraint("employee_id", "work_date", name="uq_attendance_employee_date"),)


class LeaveType(Base):
    __tablename__ = "leave_types"
    id: Mapped[int] = mapped_column("leave_type_id", Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    annual_allowance: Mapped[int] = mapped_column("annual_limit", Integer, default=0, nullable=False)
    is_paid: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    active: Mapped[bool] = mapped_column("is_active", Boolean, default=True, nullable=False)


class LeaveApplication(Base):
    __tablename__ = "leave_applications"
    id: Mapped[int] = mapped_column("leave_id", Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.employee_id"), nullable=False)
    leave_type_id: Mapped[int] = mapped_column(ForeignKey("leave_types.leave_type_id"), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    days: Mapped[int] = mapped_column("days_requested", Integer, nullable=False)
    reason: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="Pending", nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    decided_by: Mapped[int | None] = mapped_column("reviewer_id", ForeignKey("users.user_id"))
    decided_at: Mapped[datetime | None] = mapped_column("decision_date", DateTime)
    decision_note: Mapped[str] = mapped_column(Text, default="")


class LeaveBalance(Base):
    __tablename__ = "leave_balances"
    id: Mapped[int] = mapped_column("balance_id", Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.employee_id"), nullable=False)
    leave_type_id: Mapped[int] = mapped_column(ForeignKey("leave_types.leave_type_id"), nullable=False)
    leave_year: Mapped[int] = mapped_column(Integer, nullable=False)
    opening_days: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    used_days: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    remaining_days: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    __table_args__ = (UniqueConstraint("employee_id", "leave_type_id", "leave_year", name="uq_leave_balance_employee_type_year"),)


class ProfileUpdateRequest(Base):
    __tablename__ = "profile_update_requests"
    id: Mapped[int] = mapped_column("request_id", Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.employee_id"), nullable=False)
    requested_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), nullable=False)
    requested_data: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="Pending", nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    reviewed_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.user_id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime)
    decision_note: Mapped[str] = mapped_column(Text, default="")


class PerformanceReview(Base):
    __tablename__ = "performance_reviews"
    id: Mapped[int] = mapped_column("review_id", Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.employee_id"), nullable=False)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), nullable=False)
    review_date: Mapped[date] = mapped_column(Date, default=date.today)
    period: Mapped[str] = mapped_column(String(80), default="")
    score: Mapped[float] = mapped_column("rating", Float, nullable=False)
    comments: Mapped[str] = mapped_column(Text, default="")
    review_status: Mapped[str] = mapped_column(String(20), default="Recorded")


class Training(Base):
    __tablename__ = "training"
    id: Mapped[int] = mapped_column("training_id", Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    provider: Mapped[str] = mapped_column(String(160), default="")
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.user_id"), nullable=False)


class TrainingParticipation(Base):
    __tablename__ = "training_participation"
    id: Mapped[int] = mapped_column("participation_id", Integer, primary_key=True)
    training_id: Mapped[int] = mapped_column(ForeignKey("training.training_id"), nullable=False)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.employee_id"), nullable=False)
    status: Mapped[str] = mapped_column("participation_status", String(30), default="Registered")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    __table_args__ = (UniqueConstraint("training_id", "employee_id", name="uq_training_employee"),)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column("audit_id", Integer, primary_key=True)
    actor_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.user_id"))
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column("entity_name", String(60), nullable=False)
    entity_id: Mapped[str] = mapped_column("record_id", String(40), default="")
    details: Mapped[str] = mapped_column("summary", Text, default="")
    created_at: Mapped[datetime] = mapped_column("event_time", DateTime, default=utc_now)


class Database:
    """Owns the SQLAlchemy engine and session factory."""
    def __init__(self, database_url: str | None = None):
        if database_url is None:
            database_url = f"sqlite:///{(app_data_dir() / 'lu_hrms.db').as_posix()}"
        connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
        self.engine: Engine = create_engine(database_url, future=True, echo=False, connect_args=connect_args)
        if database_url.startswith("sqlite"):
            @event.listens_for(self.engine, "connect")
            def _set_sqlite_pragma(dbapi_connection, _connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.close()
        self.SessionLocal = sessionmaker(bind=self.engine, expire_on_commit=False, class_=Session)

    def create_schema(self) -> None:
        Base.metadata.create_all(self.engine)

    @contextmanager
    def session_scope(self) -> Iterator[Session]:
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def dispose(self) -> None:
        self.engine.dispose()

    def seed_demo_data(self) -> None:
        """Create fictional demonstration records and accounts once, on a new database."""
        with self.session_scope() as s:
            if s.scalar(select(User.id).limit(1)) is not None:
                return
            role_specs = [
                ("system_admin", "System Administrator", "Full application and user administration"),
                ("hr_officer", "HR Officer", "Human-resource record maintenance and workflow administration"),
                ("department_manager", "Department Manager", "Department-scoped oversight and approvals"),
                ("employee", "Employee", "Employee self-service access"),
                ("university_management", "University Management", "Read-only aggregate workforce reporting"),
            ]
            roles = {}
            for role_key, role_name, description in role_specs:
                role = Role(role_key=role_key, role_name=role_name, description=description)
                s.add(role); s.flush(); roles[role_key] = role
            dept_specs = [
                ("HR", "Human Resources", "People operations and employee administration"),
                ("ICT", "Information Technology", "ICT services and technical support"),
                ("ACA", "Academic Affairs", "Academic operations and programme support"),
                ("FIN", "Finance", "Financial administration"),
                ("ADM", "Administration", "General institutional administration"),
            ]
            depts = {}
            for code, name, desc in dept_specs:
                obj = Department(code=code, name=name, description=desc)
                s.add(obj); s.flush(); depts[code] = obj
            pos_specs = [
                ("HR Officer", "HR"), ("HR Assistant", "HR"),
                ("IT Manager", "ICT"), ("Systems Analyst", "ICT"),
                ("Lecturer", "ACA"), ("Academic Coordinator", "ACA"),
                ("Finance Officer", "FIN"), ("Administrative Assistant", "ADM"),
            ]
            positions = {}
            for title, code in pos_specs:
                obj = Position(title=title, department_id=depts[code].id)
                s.add(obj); s.flush(); positions[(title, code)] = obj
            staff_specs = [
                ("LU-001", "Mary", "Koroma", "mary.koroma@luhrms.demo", "0760000001", "Full-time", "HR", "HR Officer", 2021),
                ("LU-002", "Abdul", "Kallon", "abdul.kallon@luhrms.demo", "0760000002", "Full-time", "ICT", "IT Manager", 2020),
                ("LU-003", "Aminata", "Conteh", "aminata.conteh@luhrms.demo", "0760000003", "Full-time", "ACA", "Lecturer", 2022),
                ("LU-004", "Joseph", "Bangura", "joseph.bangura@luhrms.demo", "0760000004", "Full-time", "ICT", "Systems Analyst", 2023),
                ("LU-005", "Fatmata", "Kamara", "fatmata.kamara@luhrms.demo", "0760000005", "Full-time", "ACA", "Academic Coordinator", 2022),
                ("LU-006", "Samuel", "Turay", "samuel.turay@luhrms.demo", "0760000006", "Contract", "FIN", "Finance Officer", 2024),
                ("LU-007", "Isata", "Sesay", "isata.sesay@luhrms.demo", "0760000007", "Full-time", "ADM", "Administrative Assistant", 2021),
                ("LU-008", "Mohamed", "Jalloh", "mohamed.jalloh@luhrms.demo", "0760000008", "Part-time", "ACA", "Lecturer", 2025),
            ]
            employees = {}
            photo_dir = app_data_dir() / "photos"
            source_photo_dir = resource_path("assets/demo_photos")
            for staff_no, first, last, email, phone, typ, dept, position, year in staff_specs:
                photo_file = source_photo_dir / (first.lower() + "_" + last.lower() + ".jpg")
                saved_photo = photo_dir / ("demo_" + photo_file.name)
                if photo_file.exists() and not saved_photo.exists():
                    shutil.copy2(photo_file, saved_photo)
                employee = Employee(
                    staff_no=staff_no, first_name=first, last_name=last, email=email,
                    phone=phone, employment_type=typ, department_id=depts[dept].id,
                    position_id=positions[(position, dept)].id,
                    start_date=date(year, 9, 1), status="Active",
                    photo_path=str(saved_photo) if saved_photo.exists() else "",
                )
                s.add(employee); s.flush(); employees[staff_no] = employee
            # Demo login accounts. All passwords are disclosed in the README and must be changed.
            users = [
                ("admin", "AdminDemo!2026", "system_admin", None),
                ("hr.officer", "HrDemo!2026", "hr_officer", "LU-001"),
                ("manager", "ManagerDemo!2026", "department_manager", "LU-002"),
                ("employee", "EmployeeDemo!2026", "employee", "LU-003"),
                ("management", "ManagementDemo!2026", "university_management", None),
            ]
            user_map = {}
            for username, password, role, staff_no in users:
                user = User(username=username, password_hash=hash_password(password), role_id=roles[role].id,
                            employee_id=employees[staff_no].id if staff_no else None,
                            must_change_password=True)
                s.add(user); s.flush(); user_map[username] = user
            leave_specs = [("Annual Leave", 20), ("Sick Leave", 10), ("Casual Leave", 5), ("Study Leave", 5)]
            leave_types = {}
            for name, allowance in leave_specs:
                obj = LeaveType(name=name, annual_allowance=allowance)
                s.add(obj); s.flush(); leave_types[name] = obj
            today = date.today()
            for employee in employees.values():
                for leave_type in leave_types.values():
                    for balance_year in (today.year, today.year + 1):
                        s.add(LeaveBalance(employee_id=employee.id, leave_type_id=leave_type.id,
                                           leave_year=balance_year, opening_days=leave_type.annual_allowance,
                                           used_days=0.0, remaining_days=float(leave_type.annual_allowance)))
            # Attendance is illustrative; it is not actual institutional data.
            for staff_no in ["LU-001", "LU-002", "LU-003", "LU-004", "LU-005", "LU-006"]:
                s.add(Attendance(employee_id=employees[staff_no].id, work_date=today,
                                 check_in=time(8, 0), status="Present", created_by=user_map["hr.officer"].id))
            pending = LeaveApplication(
                employee_id=employees["LU-003"].id, leave_type_id=leave_types["Annual Leave"].id,
                start_date=today + timedelta(days=14), end_date=today + timedelta(days=16), days=3,
                reason="Demonstration request for review.", status="Pending")
            s.add(pending)
            review = PerformanceReview(employee_id=employees["LU-003"].id,
                                       reviewer_id=user_map["hr.officer"].id, review_date=today,
                                       period=f"{today.year} Mid-year", score=4.2,
                                       comments="Illustrative demonstration review only.")
            s.add(review)
            training = Training(title="Digital Workplace Essentials", provider="LU-HRMS Demo",
                                start_date=today - timedelta(days=7), end_date=today - timedelta(days=6),
                                description="Fictional training record for demonstration.",
                                created_by=user_map["hr.officer"].id)
            s.add(training); s.flush()
            s.add(TrainingParticipation(training_id=training.id, employee_id=employees["LU-003"].id,
                                        status="Completed", completed_at=utc_now()))
            s.add(AuditLog(actor_user_id=user_map["admin"].id, action="DEMO_DATA_SEEDED",
                           entity_type="System", entity_id="1",
                           details="Initial fictional demonstration data created."))
