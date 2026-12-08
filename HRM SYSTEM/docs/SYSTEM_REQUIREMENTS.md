# System Requirements Document (SRD)

## 1. Document information

| Field | Value |
|---|---|
| Project | Limkokwing University Human Resource Management System (LU-HRMS) |
| Module | COMP318 — IT Project Management |
| Institution context | Limkokwing University of Creative Technology, Sierra Leone |
| Document | System Requirements Document |
| Version | 1.0 — implementation baseline |
| Status | Prepared for project implementation and academic review |
| Application type | Standalone Windows desktop prototype |

The lecturer has approved the HRMS project idea. This document records the proposed implementation requirements for the academic prototype. Organisational workflows, leave rules, record-retention rules and access responsibilities that have not been confirmed by authorised university personnel remain subject to validation.

## 2. Purpose

The purpose of LU-HRMS is to demonstrate a controlled desktop application for managing employee information and selected human-resource workflows in a university environment. The system is intended to reduce fragmentation of employee records in the demonstration scenario, provide traceable approval states and support role-scoped reporting. Whether the current university process has these exact weaknesses must be established through authorised research; this document does not present unverified internal practices as research findings.

## 3. Scope

### 3.1 Included in the prototype

- User authentication, sign-out and password change
- Four roles: System Administrator, HR Officer, Department Manager and Employee
- Employee directory with staff number, name, contact information, employment type, department, position, start date, status and optional photograph
- Department and job-position records
- Attendance check-in/check-out records and authorised corrections with reasons
- Leave types, leave applications, approval/rejection, status history and annual leave balances
- Basic employee performance review records
- Training programme and participation records
- Dashboard summaries and role-scoped CSV reports
- Audit history for important actions
- Local database backup and restore

### 3.2 Excluded from the first release

- Payroll computation, salary payment, tax calculations or bank integration
- Biometric fingerprint or facial-recognition devices
- GPS tracking
- Student admission, registration, examination and student-record functions
- Integration with existing university finance, identity, email, payroll or student systems
- Cloud hosting or a multi-workstation central deployment
- Automated recruitment portal, applicant tracking and online vacancy publication

## 4. User classes and permissions

| Role | Description | Main permissions |
|---|---|---|
| System Administrator | Controls user access and application configuration | Create user accounts, view all modules, manage records, audit and database restore |
| HR Officer | Maintains human-resource records | Create/edit/deactivate employees, manage departments/positions, attendance, leave decisions, reviews, training, reports, audit view and backup |
| Department Manager | Oversees one assigned department | View permitted departmental employees, attendance and leave, decide departmental leave, create reviews, register staff for training and view scoped reports |
| Employee | Uses permitted self-service functions | View own profile, record own attendance, submit/track own leave, request profile corrections for HR review, view own reviews and training participation, change own password |
| University Management | Senior management/report consumer | View aggregate workforce indicators and export aggregate summaries; no access to individual employee records |

Permissions are checked by service methods as well as reflected in the interface. Hiding a button is not treated as the security boundary.

## 5. Functional requirements

| ID | Requirement | Acceptance evidence |
|---|---|---|
| FR-01 | The system shall allow an active user to sign in using a unique username and password. | Correct credentials open the permitted workspace; incorrect credentials are rejected. |
| FR-02 | The system shall allow users to sign out and protect authenticated screens from unauthenticated access. | Sign-out closes the authenticated session and returns to the login flow. |
| FR-03 | The system shall enforce System Administrator, HR Officer, Department Manager and Employee permissions. | Automated role tests reject prohibited actions and restrict manager/employee data scope. |
| FR-04 | Authorised HR users shall create, search, view, update and deactivate employee records. | Employee create/edit/deactivate tests and UI evidence. |
| FR-05 | Authorised users shall upload or replace employee photographs using supported image formats and size limits. | JPEG/PNG/BMP upload validation and profile-directory display. |
| FR-06 | Authorised users shall create organisational departments and job positions and associate them correctly. | Department and position creation with valid relationships. |
| FR-07 | Employees shall record permitted check-in and check-out events; authorised staff shall review attendance. | Attendance records persist by employee and date. |
| FR-08 | Authorised staff shall correct attendance with a required reason; the correction shall be audited. | A correction without reason is rejected; a valid correction appears in audit history. |
| FR-09 | Employees shall submit leave requests with type, start date, end date and reason. | Valid request is saved with Pending status. |
| FR-10 | Authorised managers/HR users shall approve or reject pending leave requests and record a decision note. | Decision updates status, reviewer and timestamp. |
| FR-11 | The system shall display leave allowances, used days and remaining balances by employee, leave type and leave year. | Approved leave updates the corresponding balance; unavailable balance prevents approval. |
| FR-12 | Authorised HR/managers shall maintain basic performance-review and training-participation records. | Review and training records are saved and role-scoped. |
| FR-13 | Users shall search the employee directory within their permission scope. | Search results do not expose records outside the user's allowed scope. |
| FR-14 | Authorised users shall generate employee, attendance, leave and performance reports for their permitted scope. | CSV exports contain the permitted records and no out-of-scope records. |
| FR-15 | The system shall log important account, employee, attendance, leave, training and configuration actions. | Audit rows identify actor, action, entity, record reference and timestamp where applicable. |
| FR-16 | The system shall provide a documented process to create and restore a local database backup. | Backup creates a restorable SQLite file; restore preserves a pre-restore safety copy. |
| FR-17 | Authorised users shall export selected reports in a supported format without exposing restricted fields. | Role-scoped CSV exports are produced and validated. |
| FR-18 | The system shall display clear feedback for submitted, approved, rejected and corrected records. | UI confirmation/error messages are displayed after operations. |
| FR-19 | Employees shall be able to submit selected profile corrections for HR review; HR/System Administrator shall approve or reject each request. | Request is saved as Pending; approval applies permitted changes; decision is recorded in audit history. |
| FR-20 | University Management shall view aggregate workforce indicators and export an aggregate summary without access to individual employee details. | Management role can view counts and export summary CSV, but direct staff/leave/attendance detail queries are rejected. |

## 6. Non-functional requirements

| ID | Attribute | Requirement |
|---|---|---|
| NFR-01 | Usability | Screens shall use consistent navigation, labels, validation messages and status feedback. |
| NFR-02 | Security | Passwords shall be stored as salted adaptive/iterated hashes; plaintext passwords shall not be stored. |
| NFR-03 | Authorisation | Role restrictions shall be enforced in service methods and relevant database queries. |
| NFR-04 | Data integrity | Unique staff numbers/usernames/emails, foreign keys and date/time validation shall protect core records. |
| NFR-05 | Auditability | Sensitive corrections and approval decisions shall record an actor and reason/decision note where applicable. |
| NFR-06 | Privacy | Demo data and synthetic portraits shall be used unless real employee data and photographs are explicitly authorised. |
| NFR-07 | Portability | The academic demonstration shall run as a Windows desktop application with a local SQLite database. |
| NFR-08 | Maintainability | Database, service and UI layers shall be separated; code and build instructions shall be included. |
| NFR-09 | Reliability | Database writes shall use transactions; backup/restore shall be tested with a copied database. |
| NFR-10 | Performance | The prototype shall support the small demonstration dataset without material delay on a typical Windows laptop. |

## 7. Business rules and validation

1. Staff numbers, usernames and employee work email addresses must be unique.
2. A job position selected for an employee must belong to the selected department.
3. The first sign-in using a seeded or newly created temporary account requires a password change.
4. A normal employee may access only their linked employee record and self-service records.
5. A Department Manager may access only records assigned to the manager's linked department.
6. An employee cannot submit a leave request for another employee.
7. A leave end date cannot be earlier than its start date; start dates in the past are not accepted by the prototype.
8. Leave duration is calculated using inclusive calendar days in the prototype. This rule must be compared with approved university leave policy before operational use.
9. Pending or approved requests that overlap another pending/approved request for the same employee are rejected.
10. Leave balance is reduced only after approval. The system checks the relevant annual allowance before approval.
11. A leave decision can only be applied to a Pending request.
12. Attendance check-out cannot precede check-in. Corrections require an explanation and are added to audit history.
13. Employee photographs must be readable image files and no larger than 5 MB in the current interface.
14. Payroll, biometric and student information are outside the first-release scope.

## 8. Data entities

- Role
- User
- Employee
- ProfileUpdateRequest
- Department
- Position
- Attendance
- LeaveType
- LeaveApplication
- LeaveBalance
- PerformanceReview
- Training
- TrainingParticipation
- AuditLog

## 9. Operating environment and constraints

- Windows 10/11 desktop environment
- Python 3.11–3.14 during source execution
- PySide6 for the desktop GUI
- SQLAlchemy 2.x for database access
- SQLite for the local demonstration database
- PyInstaller for executable packaging
- One local user workstation/database per installation

The standalone SQLite application is not a multi-user central university deployment. A production rollout would require an approved central service/API and database, institutional IT ownership, access review, secure hosting, monitoring, retention rules, backup governance and authorised interfaces.

## 10. Acceptance criteria

The prototype will be considered ready for the academic demonstration when:

- all five roles can authenticate and see permitted navigation;
- employee records can be created, searched, updated and deactivated by authorised users;
- profile photos can be uploaded and displayed;
- departments and positions can be created and linked;
- attendance check-in/check-out and reasoned corrections persist;
- employees can apply for leave and authorised users can make decisions;
- leave balances update only after approval and enforce the configured example allowance;
- basic performance reviews and training records can be maintained;
- report exports respect the current user's scope;
- important actions appear in audit history;
- backup and restore can be demonstrated;
- employee profile corrections can be requested and reviewed by HR;
- University Management can view aggregate workforce information without accessing personal employee records;
- the Windows build launches successfully on the demonstration machine.

## 11. Open validation items

The project team must seek confirmation from authorised university personnel for current HR workflows, real department/unit names, role boundaries, approval routing, staff identifiers, attendance rules, leave categories and allowances, retention periods, photo notice/consent, data access and the handling of confidential records. These are not asserted as established institutional policies by this document.
