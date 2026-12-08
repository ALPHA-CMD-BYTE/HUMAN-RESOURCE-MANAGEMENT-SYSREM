# LU-HRMS User Manual

## 1. About the application

LU-HRMS is a Windows desktop academic prototype for selected university HR activities. The application uses a local SQLite database and stores employee photographs under the signed-in Windows user's Local AppData folder. Initial records and portraits are fictional demonstration data.

## 2. Requirements

- Windows 10 or Windows 11
- Python 3.11, 3.12, 3.13 or 3.14 for running from source
- An internet connection for the first dependency installation and executable build
- A writable Windows user profile directory

After a Windows executable has been built, Python is not required to run the packaged `LU-HRMS.exe`.

## 3. Installation and launch

### 3.1 Run from source

1. Extract the LU-HRMS project folder.
2. Install Python 3.11–3.14 and enable the Python PATH option.
3. Double-click `setup_windows.bat` once. This creates `.venv` and installs PySide6 and SQLAlchemy.
4. Double-click `run_windows.bat` to launch the application.
5. On the first launch, LU-HRMS creates its local database and inserts fictional sample departments, positions, employees, photographs, leave types, attendance and training records.

### 3.2 Build the Windows executable

1. Complete the setup above.
2. Double-click `build_windows.bat`.
3. Wait for PyInstaller to complete. The output is `dist\LU-HRMS.exe`.
4. Copy the executable to a suitable folder and double-click it to run.
5. Keep the executable and the per-user data directory separate. Do not delete the data directory when replacing the executable unless the demonstration data should be removed.

## 4. Initial demonstration accounts

These accounts are temporary examples and require a new password when first used.

| Username | Temporary password | Role |
|---|---|---|
| admin | AdminDemo!2026 | System Administrator |
| hr.officer | HrDemo!2026 | HR Officer |
| manager | ManagerDemo!2026 | Department Manager |
| employee | EmployeeDemo!2026 | Employee |
| management | ManagementDemo!2026 | University Management (aggregate read-only) |

The employee links are synthetic and are intended only to demonstrate access rules. The University Management account can see aggregate counts and summary exports only; it cannot open identifiable employee, attendance, leave or performance records. Do not use these credentials with a production service.

## 5. Sign in and change password

1. Open LU-HRMS.
2. Enter a username and temporary/current password.
3. On a first sign-in, the system asks for the current temporary password and a new password.
4. Enter and confirm a new password of at least 10 characters.
5. The workspace opens after the password is changed.
6. Use **Sign out** to close the authenticated workspace.

Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes, not as readable text.

## 6. Dashboard

The dashboard displays employee count, today's recorded check-ins, employees currently covered by approved leave, pending leave requests, a seven-day attendance chart, recently added staff and quick navigation actions. Values are calculated from the local database; the initial dataset is fictional.

## 7. People directory and employee records

Available to System Administrators and HR Officers for maintenance. Department Managers can view employees within their assigned department. Employees use **My profile** for their own record.

To create an employee:

1. Open **People directory**.
2. Select **Add employee**.
3. Enter staff number, first name, last name, work email and start date.
4. Add phone, employment type, department, position and status as appropriate.
5. Select **Choose photograph** to add a JPG, JPEG, PNG or BMP image (maximum 5 MB).
6. Save the record. The photograph is copied into the application's protected per-user photo directory.

To edit or deactivate a record, select the employee and use the corresponding action. Deactivation retains the historical record and disables linked login accounts. Employees cannot directly overwrite their protected profile fields; they can submit a Profile update request for HR review.

The photographs supplied with the demo dataset are generated fictional portraits, not actual university employee photographs. When changing a photograph, the new file is copied into the app's photo folder; the previous image file is not automatically deleted.

## 7.1 Employee profile update requests

Employees open **My profile**, select **Request profile update**, enter the corrected first name, last name, work email or phone number and provide a reason. The request is saved as Pending. The employee can view its status under **Profile update requests**. HR Officers and System Administrators review the request and approve or reject it with a note. An approved request applies only the permitted profile fields and records the decision in audit history. A user can have only one pending profile request at a time.

## 8. Departments and positions

System Administrators and HR Officers can create departments using a unique department code and name. They can also create job positions and associate them with a department. When assigning an employee to a position, the selected position must belong to the selected department.

The department names seeded in the database are examples, not a verified Limkokwing University organisation chart.

## 9. Attendance

Employees use **My attendance** to record their own check-in/check-out. When a check-in already exists and no check-out has been recorded, the toggle records check-out. System Administrators, HR Officers and Department Managers can select an employee within their authorised scope and record check-in or check-out.

Authorised users can correct a selected attendance record. A correction requires a reason and is recorded in audit history. Check-out cannot be earlier than check-in. The prototype does not connect to biometric devices or GPS.

## 10. Leave requests and balances

Employees select **New request**, choose a leave type, enter start and end dates and provide a reason. The request is saved as Pending. HR Officers, Department Managers and System Administrators can review a Pending request and approve or reject it with a decision note.

The leave page displays annual opening, used and remaining days by employee and leave type. An approved request reduces the applicable leave balance. A rejected request does not reduce the balance. The prototype counts inclusive calendar days and blocks overlapping Pending/Approved requests for the same employee.

Leave types and allowances in the demo database are illustrative. The university's official leave policy and approval routes must be confirmed before the application is used with real staff records.

## 11. Performance reviews

HR Officers, Department Managers and System Administrators can record a review for an employee in their permitted scope. The form captures review date, period, a rating from 1 to 5 and comments. Employees can view their own review history. These entries are basic demonstration records and do not define an official university appraisal policy.

## 12. Training and development

HR Officers and System Administrators can create training programmes. HR Officers, System Administrators and Department Managers can register employees in programmes they are authorised to manage. Participation status is recorded. Employees and managers see training information within their permitted scope.

## 13. Reports and analytics

The Reports screen can export the following role-scoped CSV files:

- Employee directory
- Attendance register
- Leave register
- Performance reviews

Select the report, choose a destination and save the CSV. Open the file using Excel or another spreadsheet program. The service layer applies the current account's data scope before generating the file.

## 13.1 University Management reporting view

The **University Management** role is a read-only reporting role. It can view aggregate counts such as active employees, recorded check-ins, employees currently on approved leave, pending leave requests and active organisational units. It can export an aggregate workforce summary CSV. It cannot open the employee directory, individual leave applications, attendance details, contact information, photographs or performance reviews.

## 14. User access management

Only the System Administrator can create accounts. Select **User access**, create a unique username, assign a temporary password, choose a role and optionally link the account to one employee. The user must change the temporary password on first sign-in. An employee should not have more than one linked account in this version.

## 15. Audit history

System Administrators and HR Officers can view records of sign-ins, employee changes, attendance actions and corrections, leave submissions and decisions, training updates, user management, password changes, backups and restores. Audit records are intended to support demonstration traceability; they do not replace a formal institutional audit or security logging service.

## 16. Backup and restore

### Create a backup

1. Open **Settings & backup**.
2. Select **Create database backup**.
3. Choose a secure location and save the `.db` file.
4. Keep the file protected because it contains employee demonstration records and account hashes.

### Restore a backup

1. Sign in as System Administrator.
2. Open **Settings & backup** and select **Restore database backup**.
3. Choose a valid LU-HRMS SQLite backup.
4. Confirm the warning. Restoring replaces the current database and creates a pre-restore safety copy beside the active database.
5. Refresh the application and confirm the expected records are present.

Restore should be performed only by an authorised system administrator. Always create a backup before restoring an older file.

## 17. Data storage

On Windows, the default storage location is `%LOCALAPPDATA%\LU-HRMS\`:

- `lu_hrms.db` — SQLite database
- `photos\` — employee photographs
- `backups\` — saved backups

The `LU_HRMS_HOME` environment variable can be set to choose a different base directory. Keep the folder private to the authorised Windows user and include it in the approved backup process.

## 18. Troubleshooting

| Problem | Suggested action |
|---|---|
| Setup cannot install PySide6/SQLAlchemy | Check internet access and run `setup_windows.bat` again. |
| Python command is not found | Reinstall Python and enable Add Python to PATH. |
| The application does not open | Run `run_windows.bat` to view any startup error. |
| Login is rejected | Check the username/password and confirm the account is active. Demo passwords must be changed at first sign-in. |
| Photograph does not display | Use a valid JPG/PNG/BMP image under 5 MB and retry. |
| A manager cannot find an employee | Confirm the employee belongs to the manager's assigned department. |
| Leave approval is rejected for insufficient balance | Review the remaining leave allowance and the configured demonstration rules. |
| A report is not saved | Choose a writable folder and confirm the CSV file extension. |
| Restore causes missing recent records | Restore the correct backup; the previous database should be retained as a `_pre_restore` copy. |

## 19. Limitations and responsible use

LU-HRMS is a standalone academic prototype. It is not yet approved for live Limkokwing University HR use. Do not enter real staff data, confidential employment records, medical details, bank details or actual photographs until the university has authorised the purpose, access, storage, retention, consent/notice, security controls and deployment environment. The app does not provide central multi-user synchronisation, biometrics, GPS, payroll or student management.
