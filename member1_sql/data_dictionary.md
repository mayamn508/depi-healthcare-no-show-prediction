# Data Dictionary

**Source:** Kaggle "Medical Appointment No Shows" (joniarroba), file `KaggleV2-May-2016.csv`
110,527 rows × 14 columns. Public hospitals, Vitória (Espírito Santo, Brazil). Appointments: 29 Apr – 8 Jun 2016.

## 1. Raw columns (source CSV)

| Raw column | Type | Meaning | Values / notes | Quality notes |
|---|---|---|---|---|
| PatientId | float (id) | Patient identifier | 62,299 unique | Stored as float; 5 ids contain decimals. Read as text to avoid damage |
| AppointmentID | int | Appointment identifier | Unique, no duplicates | — |
| Gender | text | Patient gender | F (71,840), M (38,687) | — |
| ScheduledDay | datetime (UTC) | When the appointment was booked | 2015-11-10 → 2016-06-08 | Has time component |
| AppointmentDay | datetime (UTC) | Date of the appointment | 2016-04-29 → 2016-06-08 | Always 00:00:00, so only dates are comparable |
| Age | int | Patient age in years | -1 to 115 | 1 negative; 7 rows > 100; 3,539 rows = 0 (infants, kept) |
| Neighbourhood | text | Neighbourhood of the hospital/patient area | 81 values | Some have 1–10 rows only |
| Scholarship | 0/1 | Enrolled in the Bolsa Família welfare program | 1 = yes (10,861) | — |
| Hipertension | 0/1 | Has hypertension | 1 = yes | Typo in name |
| Diabetes | 0/1 | Has diabetes | 1 = yes | — |
| Alcoholism | 0/1 | Alcoholism | 1 = yes | — |
| Handcap | 0–4 | Number/level of disabilities | 0 (108,286) … 4 (3) | Typo; NOT binary |
| SMS_received | 0/1 | Reminder SMS sent | 1 = yes | — |
| No-show | Yes/No | **Yes = patient did NOT attend** | Yes 22,319 (20.19%) | Confusing label direction |

## 2. Database tables

### locations
| Column | Type | Key | Description |
|---|---|---|---|
| location_id | INTEGER | PK | Surrogate key |
| neighbourhood | TEXT | UNIQUE | Neighbourhood name (81 rows). No lat/long available |

### patients (62,298 rows)
| Column | Type | Key | Description |
|---|---|---|---|
| patient_id | TEXT | PK | Original PatientId |
| gender | TEXT | | F / M |
| location_id | INTEGER | FK → locations | Constant per patient in the data (verified) |
| scholarship | INTEGER | | 0/1 (constant per patient, verified) |
| hypertension | INTEGER | | 0/1 |
| diabetes | INTEGER | | 0/1 |
| alcoholism | INTEGER | | 0/1 |
| handicap_level | INTEGER | | 0–4 |

### appointment_types (4 rows) — DERIVED, not in source
| Column | Type | Key | Description |
|---|---|---|---|
| appointment_type_id | INTEGER | PK | 1–4 |
| type_name | TEXT | UNIQUE | Same-day / Short notice / Planned / Long lead |
| min_lead_days, max_lead_days | INTEGER | | Lead-time range that defines the type (Long lead: no upper bound) |
| description | TEXT | | Explanation |

> The source has no appointment-type field. Types are computed from real data (days between booking and appointment): 0 / 1–7 / 8–30 / 31+. State this in the report; do not present them as clinical visit types.

### appointments (110,521 rows)
| Column | Type | Key | Description |
|---|---|---|---|
| appointment_id | INTEGER | PK | Original AppointmentID |
| patient_id | TEXT | FK → patients | |
| appointment_type_id | INTEGER | FK → appointment_types | Derived from wait_days |
| scheduled_day | TEXT | | Booking timestamp `YYYY-MM-DD HH:MM:SS` |
| appointment_day | TEXT | | Appointment date `YYYY-MM-DD` |
| wait_days | INTEGER | | appointment_day − date(scheduled_day), ≥ 0 |
| age_at_appointment | INTEGER | | 0–120 (varies per appointment, so stored here) |
| sms_received | INTEGER | | 0/1 (varies per appointment) |
| no_show | INTEGER | | **1 = missed, 0 = attended** (recoded from Yes/No) |

### data_quality_rejects (6 rows)
Rows excluded from the clean tables: 1 negative age, 5 appointments dated before their booking date.

## 3. Cleaning decisions applied in the DB
| Issue | Rows | Action |
|---|---|---|
| Age = -1 | 1 | Rejected (logged) |
| Appointment before booking date | 5 | Rejected (logged) |
| Age > 100 | 7 | Kept (consistent per patient, plausible) — Member 2/3 may treat as outliers |
| Age = 0 | 3,539 | Kept (infants) |
| Column typos | 3 | Renamed: hypertension, handicap_level, no_show |
| No-show encoding | all | Yes→1, No→0 |
| Raw CSV | — | Never modified |
