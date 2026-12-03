# Schema Design: Logical vs Physical

## Logical design (what the model means)
| Entity | Identifies | Relationship |
|---|---|---|
| Location | A neighbourhood | 1 Location → many Patients |
| Patient | A person with stable attributes (gender, scholarship, chronic conditions, handicap level) | 1 Patient → many Appointments |
| Appointment Type | A booking-lead-time category (derived) | 1 Type → many Appointments |
| Appointment | One booked visit with its outcome (`no_show`) | Many-to-one to Patient and Type |

Cardinalities (see `erd.png`): Location 1—N Patient, Patient 1—N Appointment, Appointment Type 1—N Appointment.

## Why this split (normalization, 3NF)
Verified on the data before designing:
- Constant per patient in all 62,299 patients: gender, neighbourhood, scholarship, hypertension, diabetes, alcoholism, handicap → stored once in `patients`.
- Varying per patient: **age** (1,168 patients have different ages across visits) and **SMS received** (12,185 patients) → stored in `appointments`.
- Neighbourhood names repeat across many patients → moved to `locations` to avoid repeating text and typos.
- `appointment_types` is a lookup table; `wait_days` determines the type, kept in both for easy filtering.

## Physical design (how it is stored: `01_schema.sql`)
| Decision | Reason |
|---|---|
| `patient_id` is TEXT | Source ids are floats; 5 have decimals. Text avoids precision/format loss |
| Dates stored as ISO text (`YYYY-MM-DD`) | SQLite has no date type; sorts correctly and works with `strftime` |
| `no_show` INTEGER 0/1 (1 = missed) | Matches the ML target; source "Yes/No" label direction is confusing |
| CHECK constraints (0/1 flags, age 0–120, wait_days ≥ 0, handicap 0–4) | Database itself rejects invalid rows |
| Foreign keys enabled (`PRAGMA foreign_keys = ON`) | Referential integrity |
| Indexes on `patient_id`, `appointment_day`, `appointment_type_id`, `location_id` | Speed up joins/filters used by queries and the dashboard |
| View `v_appointments_full` | One flat table for analysts, ML and dashboard |
| Table `data_quality_rejects` | Keeps the 6 excluded rows for audit |

## Known limitations
- Appointment types are derived, not recorded by the hospital.
- No lat/long per location, so maps need geocoding.
- One city and one time window (Apr–Jun 2016), so results may not generalize.
