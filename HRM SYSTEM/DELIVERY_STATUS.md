# LU-HRMS COMP318 — Delivery Status and Windows Build Guide

## What is included

This package combines the lecturer-approved HRMS project direction with the written proposal and system design, the current desktop application source, its data model and SQL schema, the system requirements document, the user manual, the data dictionary, test results, editable design diagrams and the glassmorphism UI concept.

The application is designed for Limkokwing University as an academic HRMS prototype. It contains fictional demonstration staff records and generated portrait images.

## Implemented in the source package

- Five roles: System Administrator, HR Officer, Department Manager, Employee and read-only University Management.
- Staff records, department/position setup, profile photographs and profile-change requests for HR review.
- Attendance check-in/check-out, corrections with reason and audit history.
- Leave applications, approvals/rejections and annual leave balances.
- Basic performance reviews and staff training records.
- Role-scoped reports, aggregate management summaries, user access, audit history and database backup/restore.
- A glass-inspired PySide6 desktop interface with translucent panels, gradients, soft shadows, staff profile portraits, tables and charts.

## Automated test status

The Python source passes syntax compilation and the service/database test suite has **14 passing test functions** in the development environment. The tests cover authentication, role permissions, department scoping, employee records, attendance and corrections, leave workflows and balances, profile update approval, University Management privacy, performance, training, audit, CSV reporting, backup and restore.

## Windows executable status

**A compiled Windows `.exe` is not included in this package.** The build environment used to prepare the source was not a Windows packaging environment and PySide6 could not be installed there, so it would be inaccurate to claim that a native Windows executable had been built and tested.

The package includes `setup_windows.bat`, `run_windows.bat`, `build_windows.bat` and `LU_HRMS.spec`. On the target Windows computer:

1. Install Python 3.11–3.14 and select the option to add Python to PATH.
2. Extract the complete package to a writable folder.
3. Open the `02_Application_Source` folder.
4. Double-click `setup_windows.bat` to create the virtual environment and install PySide6 and SQLAlchemy.
5. Double-click `run_windows.bat` to launch the source application.
6. To create the standalone executable, double-click `build_windows.bat`. A successful build produces `dist\LU-HRMS.exe` inside the application source folder.
7. Launch `dist\LU-HRMS.exe` and complete the first-login password change for the selected demonstration account.

The executable stores its SQLite database and photographs under the current Windows user's `%LOCALAPPDATA%\LU-HRMS\` directory, separate from the executable file.

## Demonstration accounts

| Username | Temporary password | Role |
|---|---|---|
| admin | AdminDemo!2026 | System Administrator |
| hr.officer | HrDemo!2026 | HR Officer |
| manager | ManagerDemo!2026 | Department Manager |
| employee | EmployeeDemo!2026 | Employee |
| management | ManagementDemo!2026 | University Management — aggregate read-only |

All temporary passwords must be changed at first sign-in. The accounts, staff names, contact information, attendance entries, leave requests and portraits are fictional examples.

## Important project limitations

- The desktop application is a single-workstation SQLite prototype, not a deployed central HR platform for university-wide concurrent use.
- Real university HR procedures, leave rules, department structure, approval routes and employee data have not been verified. They must be confirmed with authorised personnel before any real data is entered.
- Payroll, biometric attendance, GPS, student records, cloud deployment and integration with university systems are outside the first-release scope.
- Inclusive calendar days are used for demonstration leave calculations. This is not a claim about the university's official leave policy.
- The PySide6 GUI and Windows `.exe` must still be launched and verified on the target Windows machine before they can be described as Windows-tested.

## Recommended next practical check

Build and run the application on the target Windows laptop, then record genuine screenshots for login, dashboard, profile photos, employee directory, attendance, leave approval, reports, audit history and backup/restore. Use those screenshots in the final COMP318 project documentation and live demonstration.
