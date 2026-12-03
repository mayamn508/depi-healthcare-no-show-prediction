-- =====================================================================
-- MEMBER 1 - DATA & SQL  |  Healthcare Appointment & No-Show Prediction
-- File 2 of 3. Open healthcare_appointments.db (file 1) in "DB Browser for
-- SQLite", go to the "Execute SQL" tab, paste this file, then SELECT ONE
-- QUERY AT A TIME with the mouse and press Ctrl+Enter.
-- Every statement below is a read-only SELECT, so nothing can be broken.
--
-- What the database is: the Kaggle CSV (110,527 rows) cleaned and split into
-- 4 linked tables so every fact is stored once (3rd normal form):
--   locations (81 neighbourhoods) <- patients (62,298) <- appointments (110,521)
--   appointment_types (4 types) <- appointments
--   data_quality_rejects (6 bad rows kept aside, with the reason)
-- no_show = 1 means the patient did NOT come.
-- The 5 queries marked ">>> DEMO <<<" are the ones to run in the defence.
-- =====================================================================

-- Q0: The view joins all tables into one readable table (the dashboard uses it)
SELECT * FROM v_appointments_full LIMIT 10;

-- >>> DEMO 1 <<<  Q1: Overall totals and no-show / attendance rate
SELECT COUNT(*) AS total_appointments,
       SUM(no_show) AS no_shows,
       COUNT(*) - SUM(no_show) AS attended,
       ROUND(100.0 * SUM(no_show) / COUNT(*), 2) AS no_show_rate_pct,
       ROUND(100.0 * (COUNT(*) - SUM(no_show)) / COUNT(*), 2) AS attendance_rate_pct
FROM appointments;

-- Q2: No-show rate by gender
SELECT p.gender, COUNT(*) AS appointments, SUM(a.no_show) AS no_shows,
       ROUND(100.0 * AVG(a.no_show), 2) AS no_show_rate_pct
FROM appointments a JOIN patients p USING (patient_id)
GROUP BY p.gender;

-- Q3: No-show rate by age group (same bins as Member 2's EDA notebook; note '65+' there means age > 65)
SELECT CASE WHEN age_at_appointment <= 12 THEN '0-12'
            WHEN age_at_appointment <= 18 THEN '13-18'
            WHEN age_at_appointment <= 35 THEN '19-35'
            WHEN age_at_appointment <= 50 THEN '36-50'
            WHEN age_at_appointment <= 65 THEN '51-65'
            ELSE '65+' END AS age_group,
       COUNT(*) AS appointments,
       ROUND(100.0 * AVG(no_show), 2) AS no_show_rate_pct
FROM appointments
GROUP BY age_group
ORDER BY MIN(age_at_appointment);

-- >>> DEMO 2 <<<  Q4: No-show rate by waiting time (4 derived appointment types = Member 2's WaitingGroup)
SELECT t.type_name, COUNT(*) AS appointments,
       ROUND(100.0 * AVG(a.no_show), 2) AS no_show_rate_pct
FROM appointments a JOIN appointment_types t USING (appointment_type_id)
GROUP BY t.appointment_type_id
ORDER BY t.appointment_type_id;

-- Q4b: Same-day vs advance booking (Member 2's 2-level AppointmentType)
SELECT CASE WHEN wait_days = 0 THEN 'Same-day' ELSE 'Advance booking' END AS booking_kind,
       COUNT(*) AS appointments,
       ROUND(100.0 * AVG(no_show), 2) AS no_show_rate_pct
FROM appointments
GROUP BY booking_kind;

-- Q5: No-show rate by weekday of the appointment
SELECT CASE strftime('%w', appointment_day)
            WHEN '1' THEN '1-Mon' WHEN '2' THEN '2-Tue' WHEN '3' THEN '3-Wed'
            WHEN '4' THEN '4-Thu' WHEN '5' THEN '5-Fri' WHEN '6' THEN '6-Sat' END AS weekday,
       COUNT(*) AS appointments,
       ROUND(100.0 * AVG(no_show), 2) AS no_show_rate_pct
FROM appointments
GROUP BY weekday
ORDER BY weekday;

-- Q6: Effect of SMS reminders
SELECT sms_received, COUNT(*) AS appointments,
       ROUND(100.0 * AVG(no_show), 2) AS no_show_rate_pct
FROM appointments
GROUP BY sms_received;

-- Q7: SMS effect controlled for lead time (no same-day appointment has an SMS)
SELECT t.type_name, a.sms_received, COUNT(*) AS appointments,
       ROUND(100.0 * AVG(a.no_show), 2) AS no_show_rate_pct
FROM appointments a JOIN appointment_types t USING (appointment_type_id)
GROUP BY t.appointment_type_id, a.sms_received
ORDER BY t.appointment_type_id, a.sms_received;

-- Q8: Health conditions, scholarship and handicap
SELECT 'scholarship' AS factor, p.scholarship AS value, COUNT(*) AS appointments, ROUND(100.0*AVG(a.no_show),2) AS no_show_rate_pct
FROM appointments a JOIN patients p USING (patient_id) GROUP BY p.scholarship
UNION ALL
SELECT 'hypertension', p.hypertension, COUNT(*), ROUND(100.0*AVG(a.no_show),2)
FROM appointments a JOIN patients p USING (patient_id) GROUP BY p.hypertension
UNION ALL
SELECT 'diabetes', p.diabetes, COUNT(*), ROUND(100.0*AVG(a.no_show),2)
FROM appointments a JOIN patients p USING (patient_id) GROUP BY p.diabetes
UNION ALL
SELECT 'alcoholism', p.alcoholism, COUNT(*), ROUND(100.0*AVG(a.no_show),2)
FROM appointments a JOIN patients p USING (patient_id) GROUP BY p.alcoholism
UNION ALL
SELECT 'handicap_level', p.handicap_level, COUNT(*), ROUND(100.0*AVG(a.no_show),2)
FROM appointments a JOIN patients p USING (patient_id) GROUP BY p.handicap_level;

-- Q9: Top 10 neighbourhoods by no-show rate (min 100 appointments, same as Member 2)
SELECT l.neighbourhood, COUNT(*) AS appointments, SUM(a.no_show) AS no_shows,
       ROUND(100.0 * AVG(a.no_show), 2) AS no_show_rate_pct
FROM appointments a
JOIN patients p USING (patient_id)
JOIN locations l USING (location_id)
GROUP BY l.location_id
HAVING COUNT(*) >= 100
ORDER BY no_show_rate_pct DESC
LIMIT 10;

-- Q10: Lowest 5 neighbourhoods by no-show rate (min 100 appointments)
SELECT l.neighbourhood, COUNT(*) AS appointments,
       ROUND(100.0 * AVG(a.no_show), 2) AS no_show_rate_pct
FROM appointments a
JOIN patients p USING (patient_id)
JOIN locations l USING (location_id)
GROUP BY l.location_id
HAVING COUNT(*) >= 100
ORDER BY no_show_rate_pct ASC
LIMIT 5;

-- Q11: Weekly trend of appointments and no-shows
SELECT strftime('%Y-W%W', appointment_day) AS week, COUNT(*) AS appointments,
       SUM(no_show) AS no_shows,
       ROUND(100.0 * AVG(no_show), 2) AS no_show_rate_pct
FROM appointments
GROUP BY week
ORDER BY week;

-- >>> DEMO 3 <<<  Q12: Patients' prior no-shows vs. current outcome. Only appointments on STRICTLY EARLIER
--      DATES are counted (same-day outcomes are not known yet), so there is no data leakage.
--      Same definition as Member 3's history features.
WITH ordered AS (
    SELECT appointment_id, patient_id, no_show,
           COALESCE(SUM(no_show) OVER w, 0) AS prior_no_shows,
           COUNT(*) OVER w AS prior_appointments
    FROM appointments
    WINDOW w AS (PARTITION BY patient_id ORDER BY julianday(appointment_day)
                 RANGE BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)
)
SELECT CASE WHEN prior_appointments = 0 THEN 'first appointment'
            WHEN prior_no_shows = 0 THEN 'has history, 0 prior no-shows'
            WHEN prior_no_shows = 1 THEN '1 prior no-show'
            ELSE '2+ prior no-shows' END AS patient_history,
       COUNT(*) AS appointments,
       ROUND(100.0 * AVG(no_show), 2) AS no_show_rate_pct
FROM ordered
GROUP BY patient_history
ORDER BY no_show_rate_pct;

-- Q13: Patients with the most missed appointments
SELECT patient_id, COUNT(*) AS appointments, SUM(no_show) AS no_shows
FROM appointments
GROUP BY patient_id
HAVING SUM(no_show) >= 3
ORDER BY no_shows DESC, appointments DESC
LIMIT 10;

-- >>> DEMO 4 <<<  Q14: Data quality audit (rows excluded from the clean tables)
SELECT reason, COUNT(*) AS rows_rejected FROM data_quality_rejects GROUP BY reason;

-- >>> DEMO 5 <<<  Q15: Integrity checks (all should return 0)
SELECT 'orphan appointments' AS check_name, COUNT(*) AS violations
FROM appointments a LEFT JOIN patients p USING (patient_id) WHERE p.patient_id IS NULL
UNION ALL
SELECT 'orphan patients', COUNT(*) FROM patients p
LEFT JOIN locations l USING (location_id) WHERE l.location_id IS NULL
UNION ALL
SELECT 'appointment before scheduling', COUNT(*) FROM appointments
WHERE date(appointment_day) < date(scheduled_day);

-- =====================================================================
-- REFERENCE ONLY (do not run): the CREATE statements used to build the tables
-- =====================================================================
/*
-- =====================================================================
-- Healthcare Appointment & No-Show Prediction  |  Member 1 (Data & SQL)
-- Schema: 3NF relational design. Written for SQLite; portable to
-- PostgreSQL by changing INTEGER PRIMARY KEY -> SERIAL where needed.
-- =====================================================================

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
*/
