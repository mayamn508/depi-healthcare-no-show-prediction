"""Prediction function for the dashboard (Member 3 -> Member 4 hand-off).

Usage:
    from predict import predict_no_show
    result = predict_no_show({
        "Age": 34, "Gender": "F", "Neighbourhood": "JARDIM CAMBURI",
        "Scholarship": 0, "Hypertension": 0, "Diabetes": 0, "Alcoholism": 0, "Handicap": 0,
        "SMS_received": 1, "WaitingDays": 12, "AppointmentWeekday": "Tuesday",
        # optional (default 0 / training median):
        "prior_appointments": 3, "prior_no_shows": 1, "scheduled_hour": 9,
    })
    # -> {"probability": 0.31, "predicted_label": "No-Show", "risk_level": "Medium", ...}

`probability` is calibrated: among appointments scored ~0.30, about 30% were no-shows.
It is kept between 1% and 80%: above that the training data has too few cases to be reliable.
Risk levels (Low < 20% <= Medium < 40% <= High) are adjustable in the saved bundle.
"""
import os
import joblib
import pandas as pd
from model_utils import FEATURES, derive      # also makes CalibratedModel importable for joblib

_MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs", "no_show_model.joblib")
_bundle = None
REQUIRED = ["Age", "Gender", "Neighbourhood", "Scholarship", "Hypertension", "Diabetes",
            "Alcoholism", "Handicap", "SMS_received", "WaitingDays", "AppointmentWeekday"]


def load_bundle(path: str = _MODEL_PATH) -> dict:
    global _bundle
    if _bundle is None:
        _bundle = joblib.load(path)
    return _bundle


def get_options() -> dict:
    """Values for dashboard dropdowns (neighbourhoods, weekdays)."""
    d = load_bundle()["defaults"]
    return {"neighbourhoods": d["neighbourhoods"], "weekdays": d["weekdays"]}


def _validate(r: dict, defaults: dict) -> dict:
    missing = [k for k in REQUIRED if k not in r]
    if missing:
        raise ValueError(f"Missing required fields: {missing}")
    r = dict(r)
    r.setdefault("prior_appointments", 0)
    r.setdefault("prior_no_shows", 0)
    if r.get("scheduled_hour") is None:
        r["scheduled_hour"] = defaults["sched_hour"]
    if not 0 <= r["Age"] <= 120:
        raise ValueError("Age must be between 0 and 120")
    if r["WaitingDays"] < 0:
        raise ValueError("WaitingDays must be >= 0")
    if r["Gender"] not in ("F", "M"):
        raise ValueError("Gender must be 'F' or 'M'")
    if r["Neighbourhood"] not in defaults["neighbourhoods"]:
        raise ValueError("Unknown Neighbourhood; use get_options()['neighbourhoods']")
    if r["AppointmentWeekday"] not in defaults["weekdays"]:
        raise ValueError(f"AppointmentWeekday must be one of {defaults['weekdays']}")
    for k in ("Scholarship", "Hypertension", "Diabetes", "Alcoholism", "SMS_received"):
        if r[k] not in (0, 1):
            raise ValueError(f"{k} must be 0 or 1")
    if r["Handicap"] not in (0, 1):
        raise ValueError("Handicap must be 0 or 1 (0 = none, 1 = any disability)")
    if not 0 <= r["prior_no_shows"] <= r["prior_appointments"]:
        raise ValueError("prior_no_shows must be between 0 and prior_appointments")
    if not 0 <= r["scheduled_hour"] <= 23:
        raise ValueError("scheduled_hour must be between 0 and 23")
    r["sched_hour"] = r["scheduled_hour"]          # name used by the trained model
    return r


def _risk_level(p: float, bands: dict) -> str:
    return "High" if p >= bands["high_from"] else "Medium" if p >= bands["low_below"] else "Low"


def predict_no_show(record: dict) -> dict:
    """Score ONE appointment. Raises ValueError on invalid input."""
    b = load_bundle()
    r = _validate(record, b["defaults"])
    X = derive(pd.DataFrame([r]))[FEATURES]
    p = float(b["model"].predict_proba(X)[0, 1])
    return {"probability": round(p, 4),
            "predicted_label": "No-Show" if p >= b["model"].threshold else "Show",
            "risk_level": _risk_level(p, b["bands"]),
            "decision_threshold": round(b["model"].threshold, 4),
            "model": b["model"].model_name}


def predict_batch(df: pd.DataFrame) -> pd.DataFrame:
    """Score many appointments (same columns as predict_no_show). Returns df + 3 columns."""
    b = load_bundle()
    rows = [_validate(r, b["defaults"]) for r in df.to_dict("records")]
    X = derive(pd.DataFrame(rows))[FEATURES]
    p = b["model"].predict_proba(X)[:, 1]
    out = df.copy()
    out["probability"] = p.round(4)
    out["predicted_label"] = ["No-Show" if v >= b["model"].threshold else "Show" for v in p]
    out["risk_level"] = [_risk_level(v, b["bands"]) for v in p]
    return out
