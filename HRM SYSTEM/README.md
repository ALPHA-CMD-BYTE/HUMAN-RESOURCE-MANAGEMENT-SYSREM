# LU-HRMS — Limkokwing University Human Resource Management System

**COMP318 — IT Project Management | Windows desktop academic prototype**

LU-HRMS is a desktop Human Resource Management System prototype designed for the Limkokwing University Sierra Leone project context. It demonstrates controlled employee information management, profile photographs, organisational units and positions, attendance, leave workflows and balances, basic performance reviews, training participation, reports, role-based permissions, audit history, and local database backup/restore.

> **Project and data status:** The lecturer-approved project idea is HRMS for Limkokwing University. This application contains fictional demonstration data and generated sample portraits. It is not an authorised university HR system and must not be populated with real staff information without institutional approval.

## Technology

- Python 3.11–3.14
- PySide6 desktop GUI
- SQLAlchemy ORM
- SQLite local demonstration database
- PyInstaller Windows executable packaging

## Quick start on Windows

1. Install Python 3.11, 3.12, 3.13 or 3.14 from [python.org](https://www.python.org/downloads/windows/). During installation, enable **Add Python to PATH**.
2. Extract the complete project folder to a normal writable location.
3. Double-click `setup_windows.bat`. It creates a virtual environment and installs the application dependencies.
4. Double-click `run_windows.bat` to start LU-HRMS.
5. On first sign-in, change the temporary password when prompted.

The build script creates the single-file Windows application at `dist\LU-HRMS.exe`:

1. Run `build_windows.bat` on Windows with an internet connection.
2. After a successful build, open `dist` and run `LU-HRMS.exe`.
3. The executable stores the database and employee photos in the current Windows user's Local AppData directory, not beside the executable.

## Demonstration accounts

All initial accounts are temporary and must be changed on first sign-in.

| Username | Initial password | Role | Linked staff record |
|---|---|---|---|
| `admin` | `AdminDemo!2026` | System Administrator | System account |
| `hr.officer` | `HrDemo!2026` | HR Officer | LU-001 — Mary Koroma |
| `manager` | `ManagerDemo!2026` | Department Manager | LU-002 — Abdul Kallon |
| `employee` | `EmployeeDemo!2026` | Employee | LU-003 — Aminata Conteh |
| `management` | `ManagementDemo!2026` | University Management (aggregate read-only) | System account |

These accounts and names are fictional. Never re-use these credentials for a real system.

## Implemented modules

- Sign-in, sign-out, salted PBKDF2 password hashing, forced first-login password change
- Five application roles with permission checks in the business/service layer, including a read-only University Management reporting view
- Employee directory, search, add/edit/deactivate, employee photographs
- Department and job-position creation
- Attendance check-in/check-out and reasoned corrections with audit logging
- Leave applications, approval/rejection, annual balances and overlapping-date validation
- Employee profile-change requests with HR review and decision history
- Basic performance-review records
- Training programme creation and employee participation records
- Role-scoped CSV exports for employees, attendance, leave and performance
- User access creation for the system administrator
- Audit history
- SQLite database backup and restore, including a pre-restore safety copy

## Application data location

The application stores data in a per-user directory:

- Windows: `%LOCALAPPDATA%\LU-HRMS\`
- Database: `lu_hrms.db`
- Employee photos: `photos\`
- Backup files: `backups\`

Set `LU_HRMS_HOME` to a custom directory before launching if a separate data location is required.

## Testing

To run business-logic tests from the project directory, first install the development tools:

```bat
.venv\Scripts\python.exe -m pip install -r dev-requirements.txt
.venv\Scripts\python.exe -m pytest -q
```

The supplied tests cover authentication, password change, role restrictions, department scoping, employee creation, attendance, attendance correction, leave applications and balances, performance, training, audit history, CSV export, backup and restore.

The application source has been syntax-checked and the service/database test suite has been run in the development environment. PySide6 could not be installed in that environment because external package downloads were unavailable. Therefore, the Qt desktop interface and the Windows executable still require a Windows build and live GUI verification.

## Project structure

```text
LU_HRMS_Application/
├── assets/
│   ├── LU_HRMS.ico
│   └── demo_photos/              # fictional demonstration portraits
├── docs/
│   ├── SYSTEM_REQUIREMENTS.md
│   ├── USER_MANUAL.md
│   ├── DATA_DICTIONARY.md
│   ├── TEST_RESULTS.md
│   └── word/                     # editable Word versions of SRD, manual and dictionary
├── lu_hrms/
│   ├── database.py               # SQLAlchemy schema and seed data
│   ├── main.py                   # application entry point
│   ├── paths.py                  # per-user data and resource paths
│   ├── security.py               # password hashing and verification
│   ├── services.py               # business logic and role enforcement
│   └── ui/                       # PySide6 screens, dialogs and theme
├── tests/
│   └── test_services.py
├── LU_HRMS.spec
├── requirements.txt
├── setup_windows.bat
├── run_windows.bat
├── build_windows.bat
└── run.py
```

## Scope and deployment limitations

The prototype uses one local SQLite database on one workstation. It does not provide synchronisation across multiple staff computers, cloud hosting, central university authentication, biometric attendance, GPS tracking, student records, payroll processing or financial integrations. A production university deployment would require an approved server/API architecture, central database, access governance, security review, backup policy and institutional authorisation.

Leave duration is currently counted as inclusive calendar days. Leave types and annual allowances are seeded as demonstration settings; university policy must be confirmed before real use. Attendance rules and approval responsibilities also require validation with authorised staff.

## Development commands

```bat
.venv\Scripts\activate
python run.py
python -m pytest -q
```

## Licence and academic use

Prepared for the COMP318 academic project. Do not describe the demonstration dataset as actual university records or describe the standalone prototype as an institutional production deployment.
