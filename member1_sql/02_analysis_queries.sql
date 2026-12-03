-- =====================================================================
-- Analysis queries (SQLite syntax). no_show = 1 means the patient MISSED.
-- Each query starts with a "-- Q<n>:" label used by run_queries.py
-- =====================================================================

-- Q1: Overall totals and no-show / attendance rate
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

-- Q4: No-show rate by waiting time (4 derived appointment types = Member 2's WaitingGroup)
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

-- Q12: Patients' prior no-shows vs. current outcome (window function, no data leakage:
--      only appointments BEFORE the current one are counted)
WITH ordered AS (
    SELECT appointment_id, patient_id, no_show,
           COALESCE(SUM(no_show) OVER (PARTITION BY patient_id
                ORDER BY appointment_day, appointment_id
                ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), 0) AS prior_no_shows,
           COUNT(*) OVER (PARTITION BY patient_id
                ORDER BY appointment_day, appointment_id
                ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prior_appointments
    FROM appointments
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

-- Q14: Data quality audit (rows excluded from the clean tables)
SELECT reason, COUNT(*) AS rows_rejected FROM data_quality_rejects GROUP BY reason;

-- Q15: Integrity checks (all should return 0)
SELECT 'orphan appointments' AS check_name, COUNT(*) AS violations
FROM appointments a LEFT JOIN patients p USING (patient_id) WHERE p.patient_id IS NULL
UNION ALL
SELECT 'orphan patients', COUNT(*) FROM patients p
LEFT JOIN locations l USING (location_id) WHERE l.location_id IS NULL
UNION ALL
SELECT 'appointment before scheduling', COUNT(*) FROM appointments
WHERE date(appointment_day) < date(scheduled_day);
