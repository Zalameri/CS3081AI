-- Compiled PostgreSQL DDL preview; not executed against a PostgreSQL server.

CREATE TABLE cost_inputs (
	cost_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	period_start TEXT, 
	period_end TEXT, 
	amount FLOAT, 
	currency TEXT, 
	basis TEXT, 
	PRIMARY KEY (cost_id)
)

;

CREATE TABLE demand_targets (
	target_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	local_day TEXT, 
	target_l FLOAT, 
	approved BOOLEAN, 
	approved_at TEXT, 
	PRIMARY KEY (target_id), 
	UNIQUE (local_day)
)

;

CREATE TABLE devices (
	device_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	device_code TEXT, 
	device_type TEXT, 
	method TEXT, 
	active BOOLEAN, 
	status TEXT, 
	PRIMARY KEY (device_id), 
	UNIQUE (device_code)
)

;

CREATE TABLE planning_inputs (
	input_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	window_start TEXT, 
	window_end TEXT, 
	input_snapshot TEXT, 
	model_version TEXT, 
	PRIMARY KEY (input_id)
)

;

CREATE TABLE roles (
	role_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	role_name TEXT, 
	PRIMARY KEY (role_id), 
	UNIQUE (role_name)
)

;

CREATE TABLE weather_readings (
	weather_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	temperature_c FLOAT, 
	humidity_pct FLOAT, 
	wind_mps FLOAT, 
	observed_at TEXT, 
	validity TEXT, 
	PRIMARY KEY (weather_id)
)

;
CREATE INDEX ix_weather_time ON weather_readings (observed_at);

CREATE TABLE alarms (
	alarm_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	device_id VARCHAR(100), 
	source TEXT, 
	event_type TEXT, 
	severity TEXT, 
	state TEXT, 
	occurred_at TEXT, 
	service_impact BOOLEAN, 
	source_event_key TEXT, 
	PRIMARY KEY (alarm_id), 
	FOREIGN KEY(device_id) REFERENCES devices (device_id), 
	UNIQUE (source_event_key)
)

;
CREATE INDEX ix_alarm_impact_time ON alarms (service_impact, occurred_at);
CREATE INDEX ix_alarms_device_time ON alarms (device_id, occurred_at);

CREATE TABLE diagnostic_logs (
	entry_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	device_id VARCHAR(100) NOT NULL, 
	message TEXT, 
	occurred_at TEXT, 
	PRIMARY KEY (entry_id), 
	FOREIGN KEY(device_id) REFERENCES devices (device_id)
)

;
CREATE INDEX ix_diagnostic_device_time ON diagnostic_logs (device_id, occurred_at);

CREATE TABLE energy_readings (
	energy_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	device_id VARCHAR(100) NOT NULL, 
	period_start TEXT, 
	period_end TEXT, 
	kwh FLOAT, 
	validity TEXT, 
	PRIMARY KEY (energy_id), 
	FOREIGN KEY(device_id) REFERENCES devices (device_id)
)

;
CREATE INDEX ix_energy_interval ON energy_readings (period_start, period_end);

CREATE TABLE forecasts (
	forecast_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	input_id VARCHAR(100) NOT NULL, 
	method TEXT, 
	duration_h INTEGER, 
	water_l FLOAT, 
	energy_kwh FLOAT, 
	availability TEXT, 
	PRIMARY KEY (forecast_id), 
	FOREIGN KEY(input_id) REFERENCES planning_inputs (input_id)
)

;

CREATE TABLE telemetry (
	reading_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	device_id VARCHAR(100) NOT NULL, 
	parameter TEXT, 
	value FLOAT, 
	unit TEXT, 
	measured_at TEXT, 
	validity TEXT, 
	PRIMARY KEY (reading_id), 
	FOREIGN KEY(device_id) REFERENCES devices (device_id)
)

;
CREATE INDEX ix_telemetry_device_time ON telemetry (device_id, measured_at);

CREATE TABLE users (
	user_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	role_id VARCHAR(100) NOT NULL, 
	username TEXT, 
	password_hash TEXT, 
	active BOOLEAN, 
	PRIMARY KEY (user_id), 
	FOREIGN KEY(role_id) REFERENCES roles (role_id), 
	UNIQUE (username)
)

;

CREATE TABLE water_production (
	production_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	device_id VARCHAR(100) NOT NULL, 
	local_day TEXT, 
	liters FLOAT, 
	recorded_at TEXT, 
	validity TEXT, 
	PRIMARY KEY (production_id), 
	FOREIGN KEY(device_id) REFERENCES devices (device_id)
)

;
CREATE INDEX ix_production_day ON water_production (local_day);

CREATE TABLE water_quality_samples (
	sample_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	device_id VARCHAR(100), 
	parameter TEXT, 
	value FLOAT, 
	unit TEXT, 
	sampled_at TEXT, 
	status TEXT, 
	PRIMARY KEY (sample_id), 
	FOREIGN KEY(device_id) REFERENCES devices (device_id)
)

;
CREATE INDEX ix_quality_time ON water_quality_samples (sampled_at);

CREATE TABLE audit_logs (
	event_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	actor_user_id VARCHAR(100), 
	action TEXT, 
	outcome TEXT, 
	occurred_at TEXT, 
	PRIMARY KEY (event_id), 
	FOREIGN KEY(actor_user_id) REFERENCES users (user_id)
)

;
CREATE INDEX ix_audit_time ON audit_logs (occurred_at);

CREATE TABLE operating_plans (
	plan_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	input_id VARCHAR(100) NOT NULL, 
	forecast_id VARCHAR(100), 
	device_id VARCHAR(100), 
	status TEXT, 
	settings TEXT, 
	PRIMARY KEY (plan_id), 
	FOREIGN KEY(input_id) REFERENCES planning_inputs (input_id), 
	FOREIGN KEY(forecast_id) REFERENCES forecasts (forecast_id), 
	FOREIGN KEY(device_id) REFERENCES devices (device_id)
)

;

CREATE TABLE reports (
	report_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	requested_by VARCHAR(100) NOT NULL, 
	period_start TEXT, 
	period_end TEXT, 
	indicators TEXT, 
	created_at TEXT, 
	PRIMARY KEY (report_id), 
	FOREIGN KEY(requested_by) REFERENCES users (user_id)
)

;

CREATE TABLE security_settings (
	setting_key VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	updated_by VARCHAR(100), 
	setting_value TEXT, 
	updated_at TEXT, 
	PRIMARY KEY (setting_key), 
	FOREIGN KEY(updated_by) REFERENCES users (user_id)
)

;

CREATE TABLE sessions (
	session_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	user_id VARCHAR(100) NOT NULL, 
	PRIMARY KEY (session_id), 
	FOREIGN KEY(user_id) REFERENCES users (user_id)
)

;

CREATE TABLE verification_records (
	verification_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	alarm_id VARCHAR(100), 
	device_id VARCHAR(100) NOT NULL, 
	technician_user_id VARCHAR(100) NOT NULL, 
	check_type TEXT, 
	result TEXT, 
	verified_at TEXT, 
	PRIMARY KEY (verification_id), 
	FOREIGN KEY(alarm_id) REFERENCES alarms (alarm_id), 
	FOREIGN KEY(device_id) REFERENCES devices (device_id), 
	FOREIGN KEY(technician_user_id) REFERENCES users (user_id)
)

;

CREATE TABLE command_logs (
	command_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	plan_id VARCHAR(100) NOT NULL, 
	device_id VARCHAR(100) NOT NULL, 
	state TEXT, 
	sent_at TEXT, 
	ack_at TEXT, 
	idempotency_key TEXT, 
	PRIMARY KEY (command_id), 
	FOREIGN KEY(plan_id) REFERENCES operating_plans (plan_id), 
	FOREIGN KEY(device_id) REFERENCES devices (device_id), 
	UNIQUE (idempotency_key)
)

;

CREATE TABLE operator_decisions (
	decision_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	plan_id VARCHAR(100) NOT NULL, 
	operator_user_id VARCHAR(100) NOT NULL, 
	action TEXT, 
	decided_at TEXT, 
	PRIMARY KEY (decision_id), 
	UNIQUE (plan_id), 
	FOREIGN KEY(plan_id) REFERENCES operating_plans (plan_id), 
	FOREIGN KEY(operator_user_id) REFERENCES users (user_id)
)

;

CREATE TABLE safety_checks (
	check_id VARCHAR(100) NOT NULL, 
	payload TEXT NOT NULL, 
	plan_id VARCHAR(100) NOT NULL, 
	rule_name TEXT, 
	result TEXT, 
	checked_at TEXT, 
	PRIMARY KEY (check_id), 
	FOREIGN KEY(plan_id) REFERENCES operating_plans (plan_id)
)

;
