"""Fast checks (no browser): numbers, filters and the prediction function.  Run: python tests/test_data.py"""
import os, sys, sqlite3
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE); sys.path.insert(0, os.path.join(BASE, "ml"))
import data
from predict import predict_no_show

fails = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL "), name, detail)
    if not cond: fails.append(name)

df = data.load_data(); k = data.kpis(df)
con = sqlite3.connect(data.DB_PATH)
check("total appointments = DB", k["total"] == con.execute("select count(*) from appointments").fetchone()[0] == 110521, str(k["total"]))
check("no-shows = DB", k["no_shows"] == con.execute("select sum(no_show) from appointments").fetchone()[0] == 22314)
check("no-show rate 20.19%", abs(k["no_show_rate"] - 20.19) < 0.01 and abs(k["attendance_rate"] - 79.81) < 0.01)
ages = data.rate_by(df, "age_group").set_index("age_group")["rate"].round(2).to_dict()
check("age-group rates match Member 2", ages == {"0-12": 20.47, "13-18": 26.05, "19-35": 23.83, "36-50": 20.32, "51-65": 16.55, "65+": 15.53}, str(ages))
adv = con.execute("select count(*) from v_appointments_full where appointment_type != 'Same-day'").fetchone()[0]
check("type filter (exclude Same-day)", len(data.filter_df(df, types=["Short notice", "Planned", "Long lead"])) == adv, str(adv))
check("empty type selection -> 0 rows", len(data.filter_df(df, types=[])) == 0)
check("date filter", len(data.filter_df(df, "2016-05-02", "2016-05-02")) == con.execute("select count(*) from appointments where appointment_day='2016-05-02'").fetchone()[0])
check("location filter", len(data.filter_df(df, hoods=["JARDIM CAMBURI"])) == 7717)
base = {"Age": 34, "Gender": "F", "Neighbourhood": "JARDIM CAMBURI", "Scholarship": 0, "Hypertension": 0, "Diabetes": 0,
        "Alcoholism": 0, "Handicap": 0, "SMS_received": 0, "WaitingDays": 0, "AppointmentWeekday": "Tuesday"}
a, b = predict_no_show(base), predict_no_show({**base, "WaitingDays": 30, "prior_appointments": 4, "prior_no_shows": 3})
check("predictor: same-day lower than long wait + history", a["probability"] < b["probability"], f'{a["probability"]} < {b["probability"]}')
check("probabilities stay within 1%-80%", 0.01 <= a["probability"] <= b["probability"] <= 0.80)
try: predict_no_show({**base, "Age": -1}); check("invalid age rejected", False)
except ValueError: check("invalid age rejected", True)
print("\nALL PASSED" if not fails else f"\nFAILED: {fails}"); sys.exit(1 if fails else 0)
