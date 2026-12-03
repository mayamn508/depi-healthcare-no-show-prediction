"""Shared feature engineering + model wrapper (used by training AND prediction).

Everything that must be identical between training and the dashboard lives here.
"""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.isotonic import IsotonicRegression

TARGET = "NoShow"                      # 1 = patient did NOT attend

NUM = ["Age", "WaitingDays", "log_wait", "prior_appointments",
       "prior_no_shows", "prior_no_show_rate", "sched_hour"]
BIN = ["Scholarship", "Hypertension", "Diabetes", "Alcoholism", "Handicap",
       "SMS_received", "same_day", "has_history"]
CAT = ["Gender", "AppointmentWeekday", "Neighbourhood"]
FEATURES = NUM + BIN + CAT


def add_history_features(df: pd.DataFrame) -> pd.DataFrame:
    """Per-patient history built ONLY from appointments on strictly EARLIER dates.

    An earlier appointment's outcome is already known on the day of the current one,
    so this leaks nothing from the future. Same-day appointments of the same patient
    are not counted.
    """
    d = df.copy()
    d["_day"] = pd.to_datetime(d["AppointmentDay"])
    daily = (d.groupby(["PatientId", "_day"])
              .agg(n=(TARGET, "size"), ns=(TARGET, "sum"))
              .reset_index().sort_values(["PatientId", "_day"]))
    g = daily.groupby("PatientId")
    daily["prior_appointments"] = g["n"].cumsum() - daily["n"]
    daily["prior_no_shows"] = g["ns"].cumsum() - daily["ns"]
    d = d.merge(daily[["PatientId", "_day", "prior_appointments", "prior_no_shows"]],
                on=["PatientId", "_day"], how="left")
    d["sched_hour"] = pd.to_datetime(d["ScheduledDay"]).dt.hour
    return d.drop(columns="_day")


def derive(d: pd.DataFrame) -> pd.DataFrame:
    """Derived columns shared by training and prediction."""
    d = d.copy()
    d["log_wait"] = np.log1p(d["WaitingDays"])
    pa = d["prior_appointments"].astype(float)
    d["prior_no_show_rate"] = np.where(pa > 0, d["prior_no_shows"] / pa.clip(lower=1), 0.0)
    d["has_history"] = (pa > 0).astype(int)
    d["same_day"] = (d["WaitingDays"] == 0).astype(int)
    return d


def make_preprocessor() -> ColumnTransformer:
    return ColumnTransformer([
        ("num", StandardScaler(), NUM),
        ("bin", "passthrough", BIN),
        ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=100,
                              sparse_output=False), CAT),
    ])


class CalibratedModel:
    """Fitted pipeline + isotonic calibration map + decision threshold.

    The isotonic map is fitted on OUT-OF-FOLD scores of the training set, so the
    returned probability is an honest estimate (a score of 0.30 ~ 30% no-show).
    """
    def __init__(self, pipeline, iso, threshold, model_name):
        self.pipeline, self.iso = pipeline, iso
        self.threshold, self.model_name = float(threshold), model_name

    def raw_scores(self, X):
        return self.pipeline.predict_proba(X)[:, 1]

    # Isotonic calibration is a step function: its top step is fitted on very few
    # examples and can reach exactly 1.0, which would be an unjustified claim.
    # Probabilities are therefore kept inside [PROB_MIN, PROB_MAX].
    PROB_MIN, PROB_MAX = 0.01, 0.80

    def predict_proba(self, X):
        p = np.clip(self.iso.predict(self.raw_scores(X)), self.PROB_MIN, self.PROB_MAX)
        return np.column_stack([1 - p, p])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= self.threshold).astype(int)
