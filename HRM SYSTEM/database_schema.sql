-- LU-HRMS database schema generated from the implemented SQLAlchemy models.
-- Demo data is not included. Foreign-key enforcement is enabled by the application.
PRAGMA foreign_keys = ON;

CREATE TABLE leave_types (
	leave_type_id INTEGER NOT NULL, 
	name VARCHAR(60) NOT NULL, 
	annual_limit INTEGER NOT NULL, 
	is_paid BOOLEAN NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	PRIMARY KEY (leave_type_id), 
	UNIQUE (name)
);

CREATE TABLE org_units (
	unit_id INTEGER NOT NULL, 
	unit_code VARCHAR(30) NOT NULL, 
	unit_name VARCHAR(120) NOT NULL, 
	unit_type VARCHAR(40) NOT NULL, 
	parent_unit_id INTEGER, 
	description TEXT NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (unit_id), 
	UNIQUE (unit_code), 
	UNIQUE (unit_name), 
	FOREIGN KEY(parent_unit_id) REFERENCES org_units (unit_id)
);

CREATE TABLE roles (
	role_id INTEGER NOT NULL, 
	role_key VARCHAR(40) NOT NULL, 
	role_name VARCHAR(60) NOT NULL, 
	description TEXT NOT NULL, 
	PRIMARY KEY (role_id), 
	UNIQUE (role_key), 
	UNIQUE (role_name)
);

CREATE TABLE positions (
	position_id INTEGER NOT NULL, 
	title VARCHAR(120) NOT NULL, 
	unit_id INTEGER, 
	category VARCHAR(40) NOT NULL, 
	description TEXT NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	PRIMARY KEY (position_id), 
	CONSTRAINT uq_position_title_unit UNIQUE (title, unit_id), 
	FOREIGN KEY(unit_id) REFERENCES org_units (unit_id)
);

CREATE TABLE employees (
	employee_id INTEGER NOT NULL, 
	staff_no VARCHAR(40) NOT NULL, 
	first_name VARCHAR(80) NOT NULL, 
	last_name VARCHAR(80) NOT NULL, 
	work_email VARCHAR(150) NOT NULL, 
	phone VARCHAR(30) NOT NULL, 
	employment_category VARCHAR(40) NOT NULL, 
	unit_id INTEGER, 
	position_id INTEGER, 
	supervisor_id INTEGER, 
	hire_date DATE NOT NULL, 
	employment_status VARCHAR(30) NOT NULL, 
	photo_path TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (employee_id), 
	UNIQUE (staff_no), 
	UNIQUE (work_email), 
	FOREIGN KEY(unit_id) REFERENCES org_units (unit_id), 
	FOREIGN KEY(position_id) REFERENCES positions (position_id), 
	FOREIGN KEY(supervisor_id) REFERENCES employees (employee_id)
);

CREATE TABLE leave_balances (
	balance_id INTEGER NOT NULL, 
	employee_id INTEGER NOT NULL, 
	leave_type_id INTEGER NOT NULL, 
	leave_year INTEGER NOT NULL, 
	opening_days FLOAT NOT NULL, 
	used_days FLOAT NOT NULL, 
	remaining_days FLOAT NOT NULL, 
	PRIMARY KEY (balance_id), 
	CONSTRAINT uq_leave_balance_employee_type_year UNIQUE (employee_id, leave_type_id, leave_year), 
	FOREIGN KEY(employee_id) REFERENCES employees (employee_id), 
	FOREIGN KEY(leave_type_id) REFERENCES leave_types (leave_type_id)
);

CREATE TABLE users (
	user_id INTEGER NOT NULL, 
	username VARCHAR(80) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	role_id INTEGER NOT NULL, 
	employee_id INTEGER, 
	is_active BOOLEAN NOT NULL, 
	must_change_password BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	last_login DATETIME, 
	PRIMARY KEY (user_id), 
	UNIQUE (username), 
	FOREIGN KEY(role_id) REFERENCES roles (role_id), 
	UNIQUE (employee_id), 
	FOREIGN KEY(employee_id) REFERENCES employees (employee_id)
);

CREATE TABLE attendance (
	attendance_id INTEGER NOT NULL, 
	employee_id INTEGER NOT NULL, 
	work_date DATE NOT NULL, 
	clock_in TIME, 
	clock_out TIME, 
	status VARCHAR(30) NOT NULL, 
	correction_reason TEXT NOT NULL, 
	recorded_by INTEGER, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (attendance_id), 
	CONSTRAINT uq_attendance_employee_date UNIQUE (employee_id, work_date), 
	FOREIGN KEY(employee_id) REFERENCES employees (employee_id), 
	FOREIGN KEY(recorded_by) REFERENCES users (user_id)
);

CREATE TABLE audit_logs (
	audit_id INTEGER NOT NULL, 
	actor_user_id INTEGER, 
	action VARCHAR(80) NOT NULL, 
	entity_name VARCHAR(60) NOT NULL, 
	record_id VARCHAR(40) NOT NULL, 
	summary TEXT NOT NULL, 
	event_time DATETIME NOT NULL, 
	PRIMARY KEY (audit_id), 
	FOREIGN KEY(actor_user_id) REFERENCES users (user_id)
);

CREATE TABLE leave_applications (
	leave_id INTEGER NOT NULL, 
	employee_id INTEGER NOT NULL, 
	leave_type_id INTEGER NOT NULL, 
	start_date DATE NOT NULL, 
	end_date DATE NOT NULL, 
	days_requested INTEGER NOT NULL, 
	reason TEXT NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	submitted_at DATETIME NOT NULL, 
	reviewer_id INTEGER, 
	decision_date DATETIME, 
	decision_note TEXT NOT NULL, 
	PRIMARY KEY (leave_id), 
	FOREIGN KEY(employee_id) REFERENCES employees (employee_id), 
	FOREIGN KEY(leave_type_id) REFERENCES leave_types (leave_type_id), 
	FOREIGN KEY(reviewer_id) REFERENCES users (user_id)
);

CREATE TABLE performance_reviews (
	review_id INTEGER NOT NULL, 
	employee_id INTEGER NOT NULL, 
	reviewer_id INTEGER NOT NULL, 
	review_date DATE NOT NULL, 
	period VARCHAR(80) NOT NULL, 
	rating FLOAT NOT NULL, 
	comments TEXT NOT NULL, 
	review_status VARCHAR(20) NOT NULL, 
	PRIMARY KEY (review_id), 
	FOREIGN KEY(employee_id) REFERENCES employees (employee_id), 
	FOREIGN KEY(reviewer_id) REFERENCES users (user_id)
);

CREATE TABLE profile_update_requests (
	request_id INTEGER NOT NULL, 
	employee_id INTEGER NOT NULL, 
	requested_by_user_id INTEGER NOT NULL, 
	requested_data TEXT NOT NULL, 
	reason TEXT NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	submitted_at DATETIME NOT NULL, 
	reviewed_by_user_id INTEGER, 
	reviewed_at DATETIME, 
	decision_note TEXT NOT NULL, 
	PRIMARY KEY (request_id), 
	FOREIGN KEY(employee_id) REFERENCES employees (employee_id), 
	FOREIGN KEY(requested_by_user_id) REFERENCES users (user_id), 
	FOREIGN KEY(reviewed_by_user_id) REFERENCES users (user_id)
);

CREATE TABLE training (
	training_id INTEGER NOT NULL, 
	title VARCHAR(160) NOT NULL, 
	provider VARCHAR(160) NOT NULL, 
	start_date DATE NOT NULL, 
	end_date DATE NOT NULL, 
	description TEXT NOT NULL, 
	created_by INTEGER NOT NULL, 
	PRIMARY KEY (training_id), 
	FOREIGN KEY(created_by) REFERENCES users (user_id)
);

CREATE TABLE training_participation (
	participation_id INTEGER NOT NULL, 
	training_id INTEGER NOT NULL, 
	employee_id INTEGER NOT NULL, 
	participation_status VARCHAR(30) NOT NULL, 
	completed_at DATETIME, 
	PRIMARY KEY (participation_id), 
	CONSTRAINT uq_training_employee UNIQUE (training_id, employee_id), 
	FOREIGN KEY(training_id) REFERENCES training (training_id), 
	FOREIGN KEY(employee_id) REFERENCES employees (employee_id)
);
