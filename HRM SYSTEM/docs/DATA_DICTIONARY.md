# LU-HRMS Data Dictionary (implemented SQLite schema)

This dictionary describes the database schema used by the current application source. It is the implementation reference for the SQLAlchemy models and the generated `database_schema.sql` file. All sample records are fictional.

## 1. Entity relationships

- One **Role** can be assigned to many **Users**; each user is assigned one role.
- An **Organisational Unit** can contain many **Positions** and many **Employees**. Units may have a parent unit.
- A **Position** can be assigned to many employees.
- An **Employee** may have one linked **User** account. An employee can also have a supervisor employee record.
- An **Employee** can have multiple **Attendance** records, **Leave Applications**, **Leave Balances**, **Profile Update Requests**, **Performance Reviews** and **Training Participation** records.
- Each leave application references one **Leave Type**. Leave balances are maintained per employee, leave type and leave year.
- A **Training** programme may have many employee participation records.
- **Audit Logs** can reference the user who performed the action.

## 2. Tables and fields

### 2.1 ROLES

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| role_id | INTEGER | PK | Unique role identifier |
| role_key | VARCHAR(40) | UNIQUE, NOT NULL | Programmatic role key |
| role_name | VARCHAR(60) | UNIQUE, NOT NULL | Human-readable role name |
| description | TEXT | | Role purpose and scope |

### 2.2 ORG_UNITS

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| unit_id | INTEGER | PK | Unit identifier |
| unit_code | VARCHAR(30) | UNIQUE, NOT NULL | Short unit code |
| unit_name | VARCHAR(120) | UNIQUE, NOT NULL | Unit or department name |
| unit_type | VARCHAR(40) | | Unit classification |
| parent_unit_id | INTEGER | FK → org_units.unit_id | Optional parent unit |
| description | TEXT | | Unit description |
| is_active | BOOLEAN | NOT NULL | Whether the unit is active |
| created_at | DATETIME | | Record creation timestamp |

### 2.3 POSITIONS

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| position_id | INTEGER | PK | Position identifier |
| title | VARCHAR(120) | NOT NULL | Position title |
| unit_id | INTEGER | FK → org_units.unit_id | Department/unit owning the position |
| category | VARCHAR(40) | | Position category |
| description | TEXT | | Position description |
| is_active | BOOLEAN | NOT NULL | Active status |

A unique constraint prevents duplicate position titles within the same unit.

### 2.4 EMPLOYEES

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| employee_id | INTEGER | PK | Employee identifier |
| staff_no | VARCHAR(40) | UNIQUE, NOT NULL | Institutional-style staff number in the prototype |
| first_name | VARCHAR(80) | NOT NULL | First name |
| last_name | VARCHAR(80) | NOT NULL | Last name |
| work_email | VARCHAR(150) | UNIQUE, NOT NULL | Work email address |
| phone | VARCHAR(30) | | Contact phone |
| employment_category | VARCHAR(40) | | Full-time, part-time, contract, etc. |
| unit_id | INTEGER | FK → org_units.unit_id | Assigned unit |
| position_id | INTEGER | FK → positions.position_id | Assigned position |
| supervisor_id | INTEGER | FK → employees.employee_id | Optional supervisor |
| hire_date | DATE | | Employment start date |
| employment_status | VARCHAR(30) | | Active, inactive or other controlled status |
| photo_path | TEXT | | Per-user local path to employee photograph |
| created_at | DATETIME | | Creation timestamp |
| updated_at | DATETIME | | Last update timestamp |

### 2.5 USERS

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| user_id | INTEGER | PK | Account identifier |
| username | VARCHAR(80) | UNIQUE, NOT NULL | Sign-in name |
| password_hash | VARCHAR(255) | NOT NULL | Salted PBKDF2 hash; never plaintext |
| role_id | INTEGER | FK → roles.role_id | Assigned role |
| employee_id | INTEGER | UNIQUE, FK → employees.employee_id | Optional linked employee |
| is_active | BOOLEAN | NOT NULL | Whether the account can sign in |
| must_change_password | BOOLEAN | NOT NULL | Forces first-login password change |
| created_at | DATETIME | | Account creation timestamp |
| last_login | DATETIME | | Most recent successful login |

### 2.6 ATTENDANCE

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| attendance_id | INTEGER | PK | Attendance row identifier |
| employee_id | INTEGER | FK → employees.employee_id | Employee concerned |
| work_date | DATE | NOT NULL | Attendance date |
| clock_in | TIME | | Check-in time |
| clock_out | TIME | | Check-out time |
| status | VARCHAR(30) | | Present, late, absent, half-day or excused |
| correction_reason | TEXT | | Notes and correction reason |
| recorded_by | INTEGER | FK → users.user_id | Account recording the event |
| updated_at | DATETIME | | Last update timestamp |

A unique constraint allows one attendance summary row per employee and work date.

### 2.7 LEAVE_TYPES

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| leave_type_id | INTEGER | PK | Leave-type identifier |
| name | VARCHAR(60) | UNIQUE, NOT NULL | Leave type name |
| annual_limit | INTEGER | NOT NULL | Demonstration annual allowance in days |
| is_paid | BOOLEAN | NOT NULL | Paid/unpaid indicator |
| is_active | BOOLEAN | NOT NULL | Availability status |

### 2.8 LEAVE_APPLICATIONS

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| leave_id | INTEGER | PK | Application identifier |
| employee_id | INTEGER | FK → employees.employee_id | Applicant |
| leave_type_id | INTEGER | FK → leave_types.leave_type_id | Selected leave category |
| start_date | DATE | NOT NULL | First requested day |
| end_date | DATE | NOT NULL | Last requested day |
| days_requested | INTEGER | NOT NULL | Inclusive calendar day count |
| reason | TEXT | | Applicant's explanation |
| status | VARCHAR(20) | NOT NULL | Pending, approved or rejected |
| submitted_at | DATETIME | | Submission timestamp |
| reviewer_id | INTEGER | FK → users.user_id | Account making the decision |
| decision_date | DATETIME | | Decision timestamp |
| decision_note | TEXT | | Reviewer's note |

### 2.9 LEAVE_BALANCES

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| balance_id | INTEGER | PK | Balance row identifier |
| employee_id | INTEGER | FK → employees.employee_id | Employee owner |
| leave_type_id | INTEGER | FK → leave_types.leave_type_id | Leave category |
| leave_year | INTEGER | NOT NULL | Leave year |
| opening_days | FLOAT | NOT NULL | Starting allowance |
| used_days | FLOAT | NOT NULL | Approved days used |
| remaining_days | FLOAT | NOT NULL | Available days |

A unique constraint applies to employee, leave type and leave year.

### 2.10 PROFILE_UPDATE_REQUESTS

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| request_id | INTEGER | PK | Profile request identifier |
| employee_id | INTEGER | FK → employees.employee_id | Employee requesting the change |
| requested_by_user_id | INTEGER | FK → users.user_id | Submitting account |
| requested_data | TEXT | NOT NULL | JSON object containing permitted new values |
| reason | TEXT | NOT NULL | Reason for the request |
| status | VARCHAR(20) | NOT NULL | Pending, approved or rejected |
| submitted_at | DATETIME | | Submission timestamp |
| reviewed_by_user_id | INTEGER | FK → users.user_id | HR/admin reviewer |
| reviewed_at | DATETIME | | Review timestamp |
| decision_note | TEXT | | Reviewer note |

### 2.11 PERFORMANCE_REVIEWS

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| review_id | INTEGER | PK | Review identifier |
| employee_id | INTEGER | FK → employees.employee_id | Reviewed employee |
| reviewer_id | INTEGER | FK → users.user_id | Reviewer account |
| review_date | DATE | | Review date |
| period | VARCHAR(80) | | Review period description |
| rating | FLOAT | NOT NULL | Rating from 1 to 5 |
| comments | TEXT | | Review comments |
| review_status | VARCHAR(20) | | Record status |

### 2.12 TRAINING

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| training_id | INTEGER | PK | Training identifier |
| title | VARCHAR(160) | NOT NULL | Programme title |
| provider | VARCHAR(160) | | Training provider |
| start_date | DATE | NOT NULL | Programme start date |
| end_date | DATE | NOT NULL | Programme end date |
| description | TEXT | | Programme description |
| created_by | INTEGER | FK → users.user_id | Account creating the programme |

### 2.13 TRAINING_PARTICIPATION

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| participation_id | INTEGER | PK | Participation row identifier |
| training_id | INTEGER | FK → training.training_id | Training programme |
| employee_id | INTEGER | FK → employees.employee_id | Participant |
| participation_status | VARCHAR(30) | | Registered or completed |
| completed_at | DATETIME | | Completion timestamp |

A unique constraint prevents registering the same employee twice for one programme.

### 2.14 AUDIT_LOGS

| Field | SQLite type | Key / rule | Description |
|---|---|---|---|
| audit_id | INTEGER | PK | Audit event identifier |
| actor_user_id | INTEGER | FK → users.user_id | Account responsible, where known |
| action | VARCHAR(80) | NOT NULL | Action code |
| entity_name | VARCHAR(60) | NOT NULL | Affected record type |
| record_id | VARCHAR(40) | | Affected record identifier |
| summary | TEXT | | Event summary and context |
| event_time | DATETIME | | Event timestamp |

## 3. Implementation notes

- SQLite stores booleans as integer values.
- Foreign-key enforcement is enabled at connection time.
- The SQLAlchemy schema is the implementation authority. Use `database_schema.sql` as the corresponding SQLite DDL export.
- Employee photographs are stored as files under the application's per-user data directory; the database stores the file path, not the image bytes.
- The database uses fictional sample data until university personnel authorise and validate any real data collection.
