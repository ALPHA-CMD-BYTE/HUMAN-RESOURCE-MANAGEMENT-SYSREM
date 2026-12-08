# LU-HRMS Test and Verification Record

## Test environment

- Python 3 development environment
- SQLAlchemy 2.x
- SQLite database engine
- pytest
- Isolated temporary SQLite databases for automated tests

## Automated service-layer test results

**Result: 14 passed, 0 failed** (latest test run in the development environment).

| Test area | Verification performed | Result |
|---|---|---|
| Authentication | Four seeded account roles can authenticate; temporary password state is returned | Pass |
| Employee privacy | Employee cannot retrieve another employee record | Pass |
| Employee authorisation | Employee role cannot create employee records | Pass |
| HR employee maintenance | HR can create employee records | Pass |
| Manager scope | Manager employee list is restricted to the assigned department | Pass |
| Attendance workflow | Check-in, check-out and duplicate check-out validation | Pass |
| Attendance correction | Reason is required; valid correction updates the record and audit log | Pass |
| Leave workflow | Employee submits a request; HR approves it | Pass |
| Leave authorisation | Employee cannot approve a leave request | Pass |
| Leave balances | Approval updates used and remaining days in the applicable year | Pass |
| Performance and training | HR can create a review, create training and enrol an employee | Pass |
| Reporting and audit | Employee CSV export contains a header; audit history records actions | Pass |
| User management | Administrator creates account; password can be changed and re-authenticated | Pass |
| Profile update request | Employee submits a correction; HR approval updates permitted fields | Pass |
| Management privacy | Management role receives aggregate counts only and cannot retrieve individual records | Pass |
| Backup/restore | SQLite backup is created; restoration recovers prior employee records | Pass |

Note: The test table above summarises the coverage of 14 automated pytest test functions. Some functions exercise multiple related assertions.

## Verification limits

- The Python modules pass syntax compilation.
- The SQLAlchemy and service layer pass the included automated tests.
- The PySide6 dependency could not be installed in this development environment because external package downloads were unavailable.
- Therefore, the Qt GUI has not been launched or visually tested here.
- A native Windows executable has not been built in this environment. `build_windows.bat` and `LU_HRMS.spec` are provided for the Windows packaging step.
- Windows-specific launch, screen layout, photo picker, installer and packaged executable testing remain pending and must be recorded after execution on the target Windows computer.

## Evidence integrity

No unexecuted GUI or Windows build checks are marked as passed. The seeded dashboard, staff, attendance, leave, review and training records are fictional demonstration data. They are not evidence about Limkokwing University’s actual employees or HR practices.
