"""Data layer: loads Member 1's database, applies Member 2's groupings, filters and KPIs."""
import os
import sqlite3
import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "data", "healthcare_appointments.db")
ML_DIR = os.path.join(BASE, "ml")

AGE_LABELS = ["0-12", "13-18", "19-35", "36-50", "51-65", "65+"]     # Member 2's bins
TYPE_ORDER = ["Same-day", "Short notice", "Planned", "Long lead"]     # Member 1's derived types
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]


def load_data() -> pd.DataFrame:
    con = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM v_appointments_full", con)
    con.close()
    df["date"] = pd.to_datetime(df["appointment_day"])
    df["age_group"] = pd.cut(df["age"], bins=[-1, 12, 18, 35, 50, 65, 120], labels=AGE_LABELS)
    df["weekday"] = pd.Categorical(df["date"].dt.day_name(), categories=WEEKDAYS, ordered=True)
    df["appointment_type"] = pd.Categorical(df["appointment_type"], categories=TYPE_ORDER, ordered=True)
    df["handicap"] = (df["handicap_level"] > 0).astype(int)
    return df


def filter_df(df, start=None, end=None, hoods=None, types=None) -> pd.DataFrame:
    """Date range (inclusive), neighbourhoods (empty = all), appointment types (empty = none)."""
    m = pd.Series(True, index=df.index)
    if start:
        m &= df["date"] >= pd.Timestamp(start)
    if end:
        m &= df["date"] <= pd.Timestamp(end)
    if hoods:
        m &= df["neighbourhood"].isin(hoods)
    if types is not None:
        m &= df["appointment_type"].isin(types)
    return df[m]


def kpis(d: pd.DataFrame) -> dict:
    n = len(d)
    ns = int(d["no_show"].sum())
    return {"total": n, "no_shows": ns, "attended": n - ns,
            "no_show_rate": 100 * ns / n if n else float("nan"),
            "attendance_rate": 100 * (n - ns) / n if n else float("nan"),
            "patients": int(d["patient_id"].nunique())}


def rate_by(d: pd.DataFrame, col: str, min_n: int = 0) -> pd.DataFrame:
    g = d.groupby(col, observed=True)["no_show"].agg(n="size", no_shows="sum").reset_index()
    g["rate"] = 100 * g["no_shows"] / g["n"]
    return g[g["n"] >= min_n]


def daily(d: pd.DataFrame) -> pd.DataFrame:
    g = d.groupby("date")["no_show"].agg(n="size", no_shows="sum").reset_index()
    g["attended"] = g["n"] - g["no_shows"]
    g["rate"] = 100 * g["no_shows"] / g["n"]
    return g
