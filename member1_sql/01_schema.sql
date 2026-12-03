-- =====================================================================
-- Healthcare Appointment & No-Show Prediction  |  Member 1 (Data & SQL)
-- Schema: 3NF relational design. Written for SQLite; portable to
-- PostgreSQL by changing INTEGER PRIMARY KEY -> SERIAL where needed.
-- =====================================================================
PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS v_appointments_full;
DROP TABLE IF EXISTS data_quality_rejects;
DROP TABLE IF EXISTS appointments;
DROP TABLE IF EXISTS appointment_types;
DROP TABLE IF EXISTS patients;
DROP TABLE IF EXISTS locations;

-- 1) Locations: one row per neighbourhood (81 in the source data)
CREATE TABLE locations (
    location_id   INTEGER PRIMARY KEY,
    neighbourhood TEXT NOT NULL UNIQUE
);

-- 2) Patients: attributes that never change per patient in the data
CREATE TABLE patients (
    patient_id     TEXT PRIMARY KEY,               -- original PatientId (kept as text, see data dictionary)
    gender         TEXT NOT NULL CHECK (gender IN ('F','M')),
    location_id    INTEGER NOT NULL REFERENCES locations(location_id),
    scholarship    INTEGER NOT NULL CHECK (scholarship  IN (0,1)),  -- Bolsa Familia welfare program
    hypertension   INTEGER NOT NULL CHECK (hypertension IN (0,1)),
    diabetes       INTEGER NOT NULL CHECK (diabetes     IN (0,1)),
    alcoholism     INTEGER NOT NULL CHECK (alcoholism   IN (0,1)),
    handicap_level INTEGER NOT NULL CHECK (handicap_level BETWEEN 0 AND 4)
);

-- 3) Appointment types.
-- NOTE: the source dataset has NO appointment-type column. These types are
-- DERIVED from real data (lead time between booking and appointment),
-- not invented. Must be stated as such in the report.
CREATE TABLE appointment_types (
    appointment_type_id INTEGER PRIMARY KEY,
    type_name           TEXT NOT NULL UNIQUE,
    min_lead_days       INTEGER NOT NULL,
    max_lead_days       INTEGER,                   -- NULL = no upper bound
    description         TEXT
);

-- 4) Appointments: one row per appointment (fact table)
CREATE TABLE appointments (
    appointment_id      INTEGER PRIMARY KEY,
    patient_id          TEXT    NOT NULL REFERENCES patients(patient_id),
    appointment_type_id INTEGER NOT NULL REFERENCES appointment_types(appointment_type_id),
    scheduled_day       TEXT    NOT NULL,          -- 'YYYY-MM-DD HH:MM:SS' (UTC)
    appointment_day     TEXT    NOT NULL,          -- 'YYYY-MM-DD'
    wait_days           INTEGER NOT NULL CHECK (wait_days >= 0),
    age_at_appointment  INTEGER NOT NULL CHECK (age_at_appointment BETWEEN 0 AND 120),
    sms_received        INTEGER NOT NULL CHECK (sms_received IN (0,1)),
    no_show             INTEGER NOT NULL CHECK (no_show IN (0,1))   -- 1 = patient did NOT attend
);

-- Rows excluded from the clean tables, kept for auditing
CREATE TABLE data_quality_rejects (
    appointment_id  INTEGER,
    patient_id      TEXT,
    reason          TEXT NOT NULL,
    age             INTEGER,
    scheduled_day   TEXT,
    appointment_day TEXT
);

CREATE INDEX idx_appt_patient ON appointments(patient_id);
CREATE INDEX idx_appt_day     ON appointments(appointment_day);
CREATE INDEX idx_appt_type    ON appointments(appointment_type_id);
CREATE INDEX idx_pat_location ON patients(location_id);

-- Convenience view for analysts / dashboard (denormalized)
CREATE VIEW v_appointments_full AS
SELECT a.appointment_id, a.patient_id, p.gender, a.age_at_appointment AS age,
       l.neighbourhood, t.type_name AS appointment_type,
       a.scheduled_day, a.appointment_day, a.wait_days,
       p.scholarship, p.hypertension, p.diabetes, p.alcoholism, p.handicap_level,
       a.sms_received, a.no_show
FROM appointments a
JOIN patients p          ON p.patient_id = a.patient_id
JOIN locations l         ON l.location_id = p.location_id
JOIN appointment_types t ON t.appointment_type_id = a.appointment_type_id;
