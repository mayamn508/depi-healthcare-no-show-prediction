"""Build healthcare_appointments.db from the raw Kaggle CSV.

Usage:  python3 build_db.py <raw_csv> <schema_sql> <output_db>
Raw CSV is never modified. Invalid rows go to data_quality_rejects.
"""
import sqlite3, sys, os
import pandas as pd

raw_csv, schema_sql, out_db = sys.argv[1:4]

# PatientId read as text so no float/scientific-notation damage is introduced
df = pd.read_csv(raw_csv, dtype={"PatientId": str})
def norm_id(s):
    f = float(s)
    return str(int(f)) if f.is_integer() else s       # 5 ids really have decimals
df["PatientId"] = df["PatientId"].map(norm_id)

sched = pd.to_datetime(df["ScheduledDay"]).dt.tz_localize(None)
appt  = pd.to_datetime(df["AppointmentDay"]).dt.tz_localize(None)
df["wait_days"] = (appt.dt.normalize() - sched.dt.normalize()).dt.days
df["scheduled_day"] = sched.dt.strftime("%Y-%m-%d %H:%M:%S")
df["appointment_day"] = appt.dt.strftime("%Y-%m-%d")

bad_age  = df["Age"] < 0
bad_wait = df["wait_days"] < 0
rejects = pd.concat([
    df[bad_age].assign(reason="Negative age"),
    df[bad_wait & ~bad_age].assign(reason="Appointment date before scheduling date"),
])
clean = df[~(bad_age | bad_wait)].copy()

def appt_type(d):
    if d == 0:  return 1
    if d <= 7:  return 2
    if d <= 30: return 3
    return 4
clean["appointment_type_id"] = clean["wait_days"].map(appt_type)
clean["no_show"] = (clean["No-show"] == "Yes").astype(int)

if os.path.exists(out_db): os.remove(out_db)
con = sqlite3.connect(out_db)
con.executescript(open(schema_sql, encoding="utf-8").read())

locs = sorted(clean["Neighbourhood"].unique())
loc_id = {n: i + 1 for i, n in enumerate(locs)}
con.executemany("INSERT INTO locations VALUES (?,?)", [(i, n) for n, i in loc_id.items()])

con.executemany("INSERT INTO appointment_types VALUES (?,?,?,?,?)", [
    (1, "Same-day",            0,  0,    "Booked and attended on the same day (derived from lead time)"),
    (2, "Short notice",        1,  7,    "Booked 1-7 days ahead (derived from lead time)"),
    (3, "Planned",             8,  30,   "Booked 8-30 days ahead (derived from lead time)"),
    (4, "Long lead",           31, None, "Booked more than 30 days ahead (derived from lead time)"),
])

pat = clean.drop_duplicates("PatientId")
con.executemany("INSERT INTO patients VALUES (?,?,?,?,?,?,?,?)", [
    (r.PatientId, r.Gender, loc_id[r.Neighbourhood], int(r.Scholarship),
     int(r.Hipertension), int(r.Diabetes), int(r.Alcoholism), int(r.Handcap))
    for r in pat.itertuples()])

con.executemany("INSERT INTO appointments VALUES (?,?,?,?,?,?,?,?,?)", [
    (int(r.AppointmentID), r.PatientId, int(r.appointment_type_id), r.scheduled_day,
     r.appointment_day, int(r.wait_days), int(r.Age), int(r.SMS_received), int(r.no_show))
    for r in clean.itertuples()])

con.executemany("INSERT INTO data_quality_rejects VALUES (?,?,?,?,?,?)", [
    (int(r.AppointmentID), r.PatientId, r.reason, int(r.Age), r.scheduled_day, r.appointment_day)
    for r in rejects.itertuples()])
con.commit()

for t in ["locations","patients","appointment_types","appointments","data_quality_rejects"]:
    print(f"{t:22s}", con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
con.close()
