"""Healthcare Appointment No-Show Dashboard (Member 4: Dashboard & Integration).

Integrates:  Member 1 database  ->  data.py (v_appointments_full view)
             Member 2 EDA       ->  groupings (age groups, waiting groups) + EDA Insights tab
             Member 3 ML model  ->  ml/predict.py + ml/outputs (Prediction tab)

Run:  python3 app.py     then open http://127.0.0.1:8050
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, dash_table, dcc, html
from sklearn.metrics import roc_auc_score, roc_curve

import data

sys.path.insert(0, data.ML_DIR)
from predict import get_options, predict_no_show  # noqa: E402  (Member 3's function)

# ----------------------------------------------------------------- data
DF = data.load_data()
OVERALL = data.kpis(DF)
D_MIN, D_MAX = DF["date"].min().date().isoformat(), DF["date"].max().date().isoformat()
HOODS = sorted(DF["neighbourhood"].unique())

ML_OUT = os.path.join(data.ML_DIR, "outputs")
METRICS = json.load(open(os.path.join(ML_OUT, "metrics.json")))
COMPARE = pd.read_csv(os.path.join(ML_OUT, "model_comparison.csv"))
IMPORTANCE = pd.read_csv(os.path.join(ML_OUT, "feature_importance.csv"))
TEST = pd.read_csv(os.path.join(ML_OUT, "test_predictions.csv")).merge(
    DF[["appointment_id", "date", "neighbourhood", "age", "wait_days", "appointment_type"]],
    left_on="AppointmentID", right_on="appointment_id", how="left")
RISK_ORDER = ["Low", "Medium", "High"]

# ----------------------------------------------------------------- style (validated reference palette)
INK, INK2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
BLUE, ORANGE, GRAY = "#2a78d6", "#eb6834", "#8b8a84"     # blue = attended / volume, orange = no-show
RISK_COLOR = {"Low": "#86b6ef", "Medium": "#2a78d6", "High": "#104281"}   # ordinal blue ramp
FONT = "-apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif"
GC = {"displayModeBar": False, "responsive": True}


def style(fig, h=340, legend=False, horizontal=False):
    fig.update_layout(height=h, margin=dict(l=48, r=72, t=28 if legend else 12, b=44),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=FONT, size=12, color=INK2), showlegend=legend,
                      legend=dict(orientation="h", y=1.14, x=0), bargap=0.35,
                      hoverlabel=dict(bgcolor="white", font=dict(color=INK, size=12)))
    fig.update_xaxes(showgrid=horizontal, gridcolor=GRID, linecolor=GRID, zeroline=False)
    fig.update_yaxes(showgrid=not horizontal, gridcolor=GRID, linecolor=GRID, zeroline=False)
    return fig


def empty_fig(msg="No appointments match the current filters", h=300):
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=14, color=INK2))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return style(fig, h)


def add_ref(fig, value, text):
    fig.add_hline(y=value, line_dash="dash", line_color=INK2, line_width=1,
                  annotation_text=text, annotation_position="right",
                  annotation_font=dict(size=11, color=INK2))


def rate_bar(d, col, h=320, labels=None, color=ORANGE):
    if d.empty:
        return empty_fig(h=h)
    g = data.rate_by(d, col)
    x = g[col].astype(str)
    if labels:
        x = x.map(labels).fillna(x)
    fig = go.Figure(go.Bar(
        x=x, y=g["rate"], marker_color=color, cliponaxis=False,
        text=g["rate"].round(1).astype(str) + "%", textposition="outside",
        customdata=np.stack([g["n"], g["no_shows"]], axis=1),
        hovertemplate="%{x}<br>No-show rate: %{y:.1f}%<br>Appointments: %{customdata[0]:,}"
                      "<br>No-shows: %{customdata[1]:,}<extra></extra>"))
    add_ref(fig, OVERALL["no_show_rate"], f"All data<br>{OVERALL['no_show_rate']:.1f}%")
    style(fig, h)
    fig.update_yaxes(title="No-show rate (%)", range=[0, max(g["rate"].max() * 1.25, 5)])
    return fig


def tile(label, value, sub=""):
    return html.Div(className="tile", children=[
        html.Div(label, className="label"), html.Div(value, className="value"),
        html.Div(sub, className="sub")])


def card(title, desc, gid, wide=False, h=320):
    # explicit pixel height: without it the graph collapses inside the card
    return html.Div(className="card wide" if wide else "card", children=[
        html.H3(title), html.P(desc, className="desc"),
        dcc.Graph(id=gid, config=GC, style={"height": f"{h}px"})])


# ----------------------------------------------------------------- app + layout
app = Dash(__name__, title="No-Show Dashboard", suppress_callback_exceptions=True)
server = app.server

OPTS = get_options()
filters = html.Div(className="filters", children=[
    html.Div([html.Label("Appointment date"),
              dcc.DatePickerRange(id="f-dates", start_date=D_MIN, end_date=D_MAX,
                                  min_date_allowed=D_MIN, max_date_allowed=D_MAX,
                                  display_format="DD MMM YYYY", clearable=False)]),
    html.Div([html.Label("Location (neighbourhood)"),
              dcc.Dropdown(id="f-hoods", options=HOODS, value=[], multi=True,
                           placeholder="All neighbourhoods")]),
    html.Div([html.Label("Appointment type"),
              dcc.Checklist(id="f-types", options=data.TYPE_ORDER, value=data.TYPE_ORDER,
                            inline=True, className="checklist"),
              html.Div("Derived from booking lead time", className="note")]),
    html.Button("Reset filters", id="f-reset", className="btn", n_clicks=0),
])

tab_overview = [
    html.Div(id="kpi-row", className="kpis"),
    html.Div(className="grid", children=[
        card("Daily appointments", "Attended vs no-show appointments per day.", "g-vol", wide=True),
        card("Daily no-show rate", "Share of each day's appointments that were missed.", "g-rate"),
        card("No-show rate by weekday", "Saturday has very few appointments, so read it with care.", "g-weekday"),
    ])]

tab_patients = [html.Div(className="grid", children=[
    card("By age group", "Teenagers and young adults miss the most; older adults the least.", "g-age"),
    card("By gender", "Small difference between women and men.", "g-gender"),
    card("By appointment type (waiting time)", "Longer lead time means more no-shows.", "g-type"),
    card("By health and social factors", "No-show rate for patients without vs with each factor.", "g-flags"),
    card("SMS reminders, within the same waiting time", "SMS looks harmful overall only because same-day bookings never get one. "
         "Compare within a waiting-time group.", "g-sms", wide=True, h=340),
])]

tab_geo = [
    html.Div("Neighbourhood names are available but coordinates are not, so patterns are shown as rankings "
             "rather than on a map. A map would need geocoding of the neighbourhoods.", className="callout"),
    html.Div(className="filters", style={"position": "static", "gridTemplateColumns": "1fr 1fr"}, children=[
        html.Div([html.Label("Minimum appointments per neighbourhood"),
                  dcc.Slider(id="geo-min", min=0, max=1000, step=50, value=100,
                             marks={0: "0", 100: "100", 500: "500", 1000: "1000"},
                             tooltip={"placement": "bottom"})]),
        html.Div([html.Label("Rank by"),
                  dcc.RadioItems(id="geo-metric", value="rate", inline=True, className="checklist",
                                 options=[{"label": "No-show rate", "value": "rate"},
                                          {"label": "Number of appointments", "value": "n"}])]),
    ]),
    html.Div(className="grid", children=[
        card("Top 15 neighbourhoods", "Ranked by the selected measure.", "g-geo-bar", h=460),
        card("Volume vs no-show rate", "Each dot is a neighbourhood; the five highest rates are labelled.", "g-geo-scatter", h=460),
        html.Div(className="card wide", children=[
            html.H3("All neighbourhoods"), html.P("Click a column header to sort.", className="desc"),
            dash_table.DataTable(
                id="geo-table", page_size=10, sort_action="native",
                style_header={"fontWeight": "700", "backgroundColor": "#f0efec", "border": "none"},
                style_cell={"fontFamily": FONT, "fontSize": 13, "padding": "6px 10px", "border": "none",
                            "borderBottom": f"1px solid {GRID}", "textAlign": "left"},
                style_header_conditional=[{"if": {"column_id": c}, "textAlign": "right"}
                                          for c in ("Appointments", "No-shows", "No-show rate (%)")],
                style_data_conditional=[{"if": {"column_id": c}, "textAlign": "right"}
                                        for c in ("Appointments", "No-shows", "No-show rate (%)")])])])]

tab_eda = [
    html.Div("Findings from Member 2's exploratory analysis, recomputed on the current filters.", className="callout"),
    html.Div(id="insights", className="insights"),
    html.Div(className="grid", children=[
        card("Correlation between variables", "Blue = negative correlation, red = positive. Values near 0 mean no linear relationship.",
             "g-corr", wide=True, h=440)])]


def metric_tile(key, label):
    return tile(label, f"{METRICS['final_model'][key]:.3f}")


tab_pred = [
    html.Div(className="section-title", children="Predict a single appointment"),
    html.Div(className="predict-wrap", children=[
        html.Div(className="card", children=[html.Div(className="form", children=[
            html.Div([html.Label("Age"), dcc.Input(id="p-age", type="number", min=0, max=120, step=1, value=34, debounce=True)]),
            html.Div([html.Label("Gender"), dcc.Dropdown(id="p-gender", clearable=False, value="F",
                      options=[{"label": "Female", "value": "F"}, {"label": "Male", "value": "M"}])]),
            html.Div([html.Label("Neighbourhood"), dcc.Dropdown(id="p-hood", clearable=False,
                      options=OPTS["neighbourhoods"], value="JARDIM CAMBURI")]),
            html.Div([html.Label("Days between booking and appointment"),
                      dcc.Input(id="p-wait", type="number", min=0, max=200, step=1, value=7, debounce=True)]),
            html.Div([html.Label("Appointment weekday"), dcc.Dropdown(id="p-weekday", clearable=False,
                      options=OPTS["weekdays"], value="Tuesday")]),
            html.Div([html.Label("Previous appointments"),
                      dcc.Input(id="p-prior", type="number", min=0, max=100, step=1, value=0, debounce=True)]),
            html.Div([html.Label("Previous no-shows"),
                      dcc.Input(id="p-prior-ns", type="number", min=0, max=100, step=1, value=0, debounce=True)]),
            html.Div(style={"gridColumn": "1 / -1"}, children=[
                html.Label("Patient factors"),
                dcc.Checklist(id="p-flags", value=[], inline=True, className="checklist", options=[
                    {"label": "SMS reminder sent", "value": "SMS_received"},
                    {"label": "Scholarship (welfare)", "value": "Scholarship"},
                    {"label": "Hypertension", "value": "Hypertension"},
                    {"label": "Diabetes", "value": "Diabetes"},
                    {"label": "Alcoholism", "value": "Alcoholism"},
                    {"label": "Disability", "value": "Handicap"}])]),
        ])]),
        html.Div(id="p-result"),
    ]),

    html.Div(className="section-title", children="Model performance (held-out test set)"),
    html.Div(className="kpis", children=[
        metric_tile("roc_auc", "ROC-AUC"), metric_tile("recall", "Recall (no-shows caught)"),
        metric_tile("precision", "Precision"), metric_tile("f1", "F1-score"),
        tile("Selected model", METRICS["final_model"]["model"], "Chosen on cross-validated AUC")]),
    html.Div(className="grid", children=[
        card("ROC curve", "How well the model ranks no-shows above attendances (1.0 is perfect, the dashed line is a coin flip).", "g-roc", h=340),
        card("Model comparison", "Test ROC-AUC of the five models. Differences are small.", "g-models", h=340),
        card("Confusion matrix", "Counts on the test set at the model's decision threshold.", "g-cm", h=340),
        card("Most important features", "Drop in AUC when the feature is shuffled.", "g-imp", h=340),
    ]),

    html.Div(className="section-title", children="Prediction results on the test set (follows the filters above)"),
    html.Div(id="pred-kpis", className="kpis"),
    html.Div(className="grid", children=[
        card("Actual no-show rate by predicted risk level", "Low < 20%, Medium 20 to 40%, High >= 40% predicted probability.", "g-risk"),
        card("Calibration", "Average predicted probability vs actual no-show rate. Close together means trustworthy probabilities.", "g-cal"),
        html.Div(className="card wide", children=[
            html.H3("Highest-risk appointments"), html.P("The 15 appointments with the highest predicted no-show probability, with what really happened.", className="desc"),
            dash_table.DataTable(
                id="pred-table", page_size=15, sort_action="native",
                style_header={"fontWeight": "700", "backgroundColor": "#f0efec", "border": "none"},
                style_cell={"fontFamily": FONT, "fontSize": 13, "padding": "6px 10px", "border": "none",
                            "borderBottom": f"1px solid {GRID}", "textAlign": "left"})])]),
]

app.layout = html.Div(className="page", children=[
    html.Div(className="header", children=[
        html.H1("Healthcare Appointment No-Show Dashboard"),
        html.P(f"Medical appointments in Vitória, Brazil ({D_MIN} to {D_MAX}). "
               f"{OVERALL['total']:,} appointments after cleaning.")]),
    filters,
    html.Div(id="f-summary", className="sub", style={"margin": "-4px 4px 10px", "fontSize": "13px", "color": INK2}),
    dcc.Tabs(id="tabs", value="overview", children=[
        dcc.Tab(label="Overview", value="overview", className="tab", children=tab_overview),
        dcc.Tab(label="Patients & appointments", value="patients", className="tab", children=tab_patients),
        dcc.Tab(label="Geography", value="geo", className="tab", children=tab_geo),
        dcc.Tab(label="EDA insights", value="eda", className="tab", children=tab_eda),
        dcc.Tab(label="Prediction", value="pred", className="tab", children=tab_pred)]),
    html.Div(className="footer", children=[
        "Data: Kaggle Medical Appointment No Shows (public hospitals, Vitória, 2016). Appointment types are derived from booking "
        "lead time, not recorded by the hospital. The prediction model is a screening tool (about 32% precision): use it to "
        "prioritise reminders and support, never to refuse or penalise patients. Results may not transfer to other hospitals or years."]),
])


# ----------------------------------------------------------------- filter helpers + callbacks
def current(start, end, hoods, types):
    return data.filter_df(DF, start, end, hoods or None, types or [])


@app.callback(Output("f-dates", "start_date"), Output("f-dates", "end_date"), Output("f-hoods", "value"),
              Output("f-types", "value"), Input("f-reset", "n_clicks"), prevent_initial_call=True)
def reset_filters(_):
    return D_MIN, D_MAX, [], data.TYPE_ORDER


FILTERS = [Input("f-dates", "start_date"), Input("f-dates", "end_date"),
           Input("f-hoods", "value"), Input("f-types", "value")]


@app.callback(Output("f-summary", "children"), *FILTERS)
def summary(start, end, hoods, types):
    d = current(start, end, hoods, types)
    return f"Showing {len(d):,} of {OVERALL['total']:,} appointments ({100 * len(d) / OVERALL['total']:.0f}%)."


@app.callback(Output("kpi-row", "children"), Output("g-vol", "figure"), Output("g-rate", "figure"),
              Output("g-weekday", "figure"), *FILTERS)
def overview(start, end, hoods, types):
    d = current(start, end, hoods, types)
    if d.empty:
        t = [tile(x, "–") for x in ("Total appointments", "No-show rate", "Attendance rate", "No-shows", "Patients")]
        return t, empty_fig(), empty_fig(), empty_fig()
    k = data.kpis(d)
    diff = k["no_show_rate"] - OVERALL["no_show_rate"]
    sub = "Same as all data" if abs(diff) < 0.05 else f"{diff:+.1f} pts vs all data ({OVERALL['no_show_rate']:.1f}%)"
    tiles = [tile("Total appointments", f"{k['total']:,}", f"{100 * k['total'] / OVERALL['total']:.0f}% of all appointments"),
             tile("No-show rate", f"{k['no_show_rate']:.1f}%", sub),
             tile("Attendance rate", f"{k['attendance_rate']:.1f}%", f"{k['attended']:,} attended"),
             tile("No-shows", f"{k['no_shows']:,}", "Missed appointments"),
             tile("Unique patients", f"{k['patients']:,}", "In the selection")]
    g = data.daily(d)
    vol = go.Figure([
        go.Bar(x=g["date"], y=g["attended"], name="Attended", marker_color=BLUE, marker_line=dict(color=SURFACE, width=1.5),
               hovertemplate="%{x|%a %d %b}<br>Attended: %{y:,}<extra></extra>"),
        go.Bar(x=g["date"], y=g["no_shows"], name="No-show", marker_color=ORANGE, marker_line=dict(color=SURFACE, width=1.5),
               hovertemplate="%{x|%a %d %b}<br>No-show: %{y:,}<extra></extra>")])
    vol.update_layout(barmode="stack")
    style(vol, 320, legend=True)
    vol.update_yaxes(title="Appointments")
    vol.update_xaxes(tickformat="%d %b")
    rate = go.Figure(go.Scatter(
        x=g["date"], y=g["rate"], mode="lines+markers", line=dict(color=ORANGE, width=2), marker=dict(size=8, line=dict(color=SURFACE, width=2)),
        customdata=g["n"], hovertemplate="%{x|%a %d %b}<br>No-show rate: %{y:.1f}%<br>Appointments: %{customdata:,}<extra></extra>"))
    add_ref(rate, OVERALL["no_show_rate"], f"All data<br>{OVERALL['no_show_rate']:.1f}%")
    style(rate, 320)
    rate.update_yaxes(title="No-show rate (%)", rangemode="tozero")
    rate.update_xaxes(tickformat="%d %b")
    return tiles, vol, rate, rate_bar(d, "weekday")


@app.callback(Output("g-age", "figure"), Output("g-gender", "figure"), Output("g-type", "figure"),
              Output("g-flags", "figure"), Output("g-sms", "figure"), *FILTERS)
def patients(start, end, hoods, types):
    d = current(start, end, hoods, types)
    if d.empty:
        return (empty_fig(),) * 5
    flags = [("Scholarship", "scholarship"), ("Hypertension", "hypertension"), ("Diabetes", "diabetes"),
             ("Alcoholism", "alcoholism"), ("Disability", "handicap")]
    fl = go.Figure()
    for val, name, color in ((0, "Without", GRAY), (1, "With", ORANGE)):
        rows = []
        for lab, col in flags:
            s = d[d[col] == val]["no_show"]
            rows.append((lab, 100 * s.mean() if len(s) else np.nan, len(s)))
        fl.add_trace(go.Bar(name=name, x=[r[0] for r in rows], y=[r[1] for r in rows], marker_color=color,
                            marker_line=dict(color=SURFACE, width=1.5), customdata=[r[2] for r in rows],
                            hovertemplate="%{x} (" + name.lower() + ")<br>No-show rate: %{y:.1f}%<br>Appointments: %{customdata:,}<extra></extra>"))
    fl.update_layout(barmode="group")
    style(fl, 320, legend=True)
    fl.update_yaxes(title="No-show rate (%)", rangemode="tozero")
    add_ref(fl, OVERALL["no_show_rate"], f"All data<br>{OVERALL['no_show_rate']:.1f}%")

    sg = d.groupby(["appointment_type", "sms_received"], observed=True)["no_show"].agg(n="size", ns="sum").reset_index()
    sg["rate"] = 100 * sg["ns"] / sg["n"]
    sms = go.Figure()
    for val, name, color in ((0, "No SMS", GRAY), (1, "SMS sent", ORANGE)):
        s = sg[sg["sms_received"] == val]
        sms.add_trace(go.Bar(name=name, x=s["appointment_type"].astype(str), y=s["rate"], marker_color=color,
                             marker_line=dict(color=SURFACE, width=1.5), customdata=s["n"],
                             text=s["rate"].round(1).astype(str) + "%", textposition="outside", cliponaxis=False,
                             hovertemplate="%{x} (" + name + ")<br>No-show rate: %{y:.1f}%<br>Appointments: %{customdata:,}<extra></extra>"))
    sms.update_layout(barmode="group")
    style(sms, 340, legend=True)
    sms.update_yaxes(title="No-show rate (%)", rangemode="tozero")
    return (rate_bar(d, "age_group"), rate_bar(d, "gender", labels={"F": "Female", "M": "Male"}),
            rate_bar(d, "appointment_type"), fl, sms)


@app.callback(Output("g-geo-bar", "figure"), Output("g-geo-scatter", "figure"), Output("geo-table", "data"),
              Output("geo-table", "columns"), Input("geo-min", "value"), Input("geo-metric", "value"), *FILTERS)
def geography(min_n, metric, start, end, hoods, types):
    d = current(start, end, hoods, types)
    g = data.rate_by(d, "neighbourhood", min_n or 0) if not d.empty else pd.DataFrame()
    cols = [{"name": n, "id": n} for n in ("Neighbourhood", "Appointments", "No-shows", "No-show rate (%)")]
    if g.empty:
        return empty_fig("No neighbourhood meets the minimum size"), empty_fig("No neighbourhood meets the minimum size"), [], cols
    top = g.sort_values("rate" if metric == "rate" else "n", ascending=False).head(15).iloc[::-1]
    is_rate = metric == "rate"
    bar = go.Figure(go.Bar(
        y=top["neighbourhood"], x=top["rate"] if is_rate else top["n"], orientation="h",
        marker_color=ORANGE if is_rate else BLUE, cliponaxis=False,
        text=(top["rate"].round(1).astype(str) + "%") if is_rate else top["n"].map("{:,}".format), textposition="outside",
        customdata=np.stack([top["n"], top["rate"]], axis=1),
        hovertemplate="%{y}<br>Appointments: %{customdata[0]:,}<br>No-show rate: %{customdata[1]:.1f}%<extra></extra>"))
    style(bar, 460, horizontal=True)
    bar.update_layout(margin=dict(l=150, r=50, t=12, b=44))
    bar.update_xaxes(title="No-show rate (%)" if is_rate else "Appointments")
    bar.update_yaxes(showgrid=False)
    lab = g.sort_values("rate", ascending=False).head(5)
    sc = go.Figure(go.Scatter(
        x=g["n"], y=g["rate"], mode="markers", marker=dict(size=9, color=ORANGE, line=dict(color=SURFACE, width=2)),
        customdata=g["neighbourhood"], hovertemplate="%{customdata}<br>Appointments: %{x:,}<br>No-show rate: %{y:.1f}%<extra></extra>"))
    sc.add_trace(go.Scatter(x=lab["n"], y=lab["rate"], mode="text", text=lab["neighbourhood"], textposition="top center",
                            textfont=dict(size=10, color=INK2), hoverinfo="skip", showlegend=False))
    add_ref(sc, OVERALL["no_show_rate"], f"All data<br>{OVERALL['no_show_rate']:.1f}%")
    style(sc, 460)
    sc.update_xaxes(title="Appointments (log scale)", type="log", showgrid=False)
    sc.update_yaxes(title="No-show rate (%)", rangemode="tozero")
    tbl = g.sort_values("rate", ascending=False)
    rows = [{"Neighbourhood": r.neighbourhood, "Appointments": int(r.n), "No-shows": int(r.no_shows),
             "No-show rate (%)": round(r.rate, 1)} for r in tbl.itertuples()]
    return bar, sc, rows, cols


@app.callback(Output("insights", "children"), Output("g-corr", "figure"), *FILTERS)
def eda(start, end, hoods, types):
    d = current(start, end, hoods, types)
    if d.empty:
        return [html.Div("No appointments match the current filters.", className="insight")], empty_fig()
    ins = []
    k = data.kpis(d)
    ins.append(html.Div(["Overall, ", html.B(f"{k['no_show_rate']:.1f}%"), f" of the {k['total']:,} appointments in this view were missed."],
                        className="insight"))
    ag = data.rate_by(d, "age_group", 200)
    if len(ag) >= 2:
        hi, lo = ag.loc[ag["rate"].idxmax()], ag.loc[ag["rate"].idxmin()]
        ins.append(html.Div(["Highest no-show age group: ", html.B(f"{hi['age_group']} ({hi['rate']:.1f}%)"),
                             ". Lowest: ", html.B(f"{lo['age_group']} ({lo['rate']:.1f}%)"), "."], className="insight"))
    sd, ad = d[d["wait_days"] == 0]["no_show"], d[d["wait_days"] > 0]["no_show"]
    if len(sd) >= 50 and len(ad) >= 50:
        ins.append(html.Div(["Same-day appointments: ", html.B(f"{100 * sd.mean():.1f}%"), " no-show, vs ",
                             html.B(f"{100 * ad.mean():.1f}%"), " when booked in advance."], className="insight"))
    s1, s0 = d[d["sms_received"] == 1]["no_show"], d[d["sms_received"] == 0]["no_show"]
    if len(s1) >= 50 and len(s0) >= 50:
        ins.append(html.Div(["With SMS: ", html.B(f"{100 * s1.mean():.1f}%"), " no-show, without: ", html.B(f"{100 * s0.mean():.1f}%"),
                             ". This looks backwards because same-day bookings get no SMS; compare within the same waiting time (Patients tab)."],
                            className="insight"))
    hd = data.rate_by(d, "neighbourhood", 100)
    if len(hd) >= 2:
        h = hd.loc[hd["rate"].idxmax()]
        ins.append(html.Div(["Highest-rate neighbourhood (100+ appointments): ", html.B(f"{h['neighbourhood']} ({h['rate']:.1f}%)"), "."],
                            className="insight"))
    cols = {"age": "Age", "wait_days": "Waiting days", "scholarship": "Scholarship", "hypertension": "Hypertension",
            "diabetes": "Diabetes", "alcoholism": "Alcoholism", "handicap": "Disability", "sms_received": "SMS received",
            "no_show": "No-show"}
    c = d[list(cols)].rename(columns=cols).corr().fillna(0).round(2)
    fig = go.Figure(go.Heatmap(z=c.values, x=c.columns, y=c.index, zmin=-1, zmax=1, xgap=2, ygap=2, showscale=False,
                               colorscale=[[0, "#2a78d6"], [0.5, "#f0efec"], [1, "#e34948"]], text=c.values,
                               texttemplate="%{text:.2f}", textfont=dict(size=11, color=INK),
                               hovertemplate="%{y} vs %{x}: %{z:.2f}<extra></extra>"))
    style(fig, 440)
    fig.update_xaxes(showgrid=False, side="bottom")
    fig.update_yaxes(showgrid=False, autorange="reversed")
    fig.update_layout(margin=dict(l=110, r=16, t=12, b=90))
    return ins, fig


# ---- prediction: live single-appointment predictor
@app.callback(Output("p-result", "children"), Input("p-age", "value"), Input("p-gender", "value"), Input("p-hood", "value"),
              Input("p-wait", "value"), Input("p-weekday", "value"), Input("p-flags", "value"), Input("p-prior", "value"),
              Input("p-prior-ns", "value"))
def live_predict(age, gender, hood, wait, weekday, flags, prior, prior_ns):
    flags = flags or []
    rec = {"Age": age, "Gender": gender, "Neighbourhood": hood, "WaitingDays": wait, "AppointmentWeekday": weekday,
           "prior_appointments": prior, "prior_no_shows": prior_ns,
           **{f: int(f in flags) for f in ("SMS_received", "Scholarship", "Hypertension", "Diabetes", "Alcoholism", "Handicap")}}
    if any(v is None for v in rec.values()):
        return html.Div(className="result", children=[html.P("Fill in every field to get a prediction.", className="error")])
    try:
        r = predict_no_show(rec)
    except ValueError as e:
        return html.Div(className="result", children=[html.P(str(e), className="error")])
    p = r["probability"]
    icon = {"Low": "✓", "Medium": "!", "High": "▲"}[r["risk_level"]]
    action = "Flag for a reminder call" if r["predicted_label"] == "No-Show" else "No extra reminder needed"
    return html.Div(className="result", style={"borderLeftColor": RISK_COLOR[r["risk_level"]]}, children=[
        html.Div("Predicted no-show probability", className="sub"),
        html.Div(f"{100 * p:.0f}%", className="big", id="p-prob"),
        html.Div(f"{icon} {r['risk_level']} risk", className="badge", id="p-risk"),
        html.Div(className="meter", children=[html.Div(style={"width": f"{min(100 * p, 100):.0f}%",
                                                              "background": RISK_COLOR[r["risk_level"]]})]),
        html.P([html.B(action), f" (the model flags appointments above {100 * r['decision_threshold']:.0f}%)."]),
        html.P(f"Out of 100 appointments like this, about {100 * p:.0f} end in a no-show. "
               f"The average across all data is {OVERALL['no_show_rate']:.0f}%."),
        html.P("Estimates are limited to 1%-80%: above that there are too few past cases to be reliable.", className="sub"),
    ])


@app.callback(Output("g-roc", "figure"), Output("g-models", "figure"), Output("g-cm", "figure"), Output("g-imp", "figure"),
              Input("tabs", "value"))
def model_figs(_):
    fpr, tpr, _t = roc_curve(TEST["actual_no_show"], TEST["probability"])
    auc = roc_auc_score(TEST["actual_no_show"], TEST["probability"])
    roc = go.Figure([go.Scatter(x=fpr, y=tpr, mode="lines", line=dict(color=BLUE, width=2), name=f"{METRICS['final_model']['model']} (AUC {auc:.3f})",
                                hovertemplate="False positive rate: %{x:.2f}<br>True positive rate: %{y:.2f}<extra></extra>"),
                     go.Scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(color=INK2, dash="dash", width=1), name="Random guess",
                                hoverinfo="skip")])
    style(roc, 340, legend=True)
    roc.update_xaxes(title="False positive rate", showgrid=True)
    roc.update_yaxes(title="True positive rate")
    c = COMPARE.sort_values("test_roc_auc")
    mod = go.Figure(go.Bar(y=c["model"], x=c["test_roc_auc"], orientation="h", marker_color=BLUE, cliponaxis=False,
                           text=c["test_roc_auc"].round(3).astype(str), textposition="outside",
                           hovertemplate="%{y}<br>ROC-AUC: %{x:.3f}<extra></extra>"))
    style(mod, 340, horizontal=True)
    mod.update_xaxes(range=[0.5, 0.8], title="ROC-AUC (test)")
    mod.update_yaxes(showgrid=False)
    mod.update_layout(margin=dict(l=130, r=40, t=12, b=44))
    fm = METRICS["final_model"]
    z = [[fm["tn"], fm["fp"]], [fm["fn"], fm["tp"]]]
    cm = go.Figure(go.Heatmap(z=z, x=["Attended", "No-show"], y=["Attended", "No-show"], showscale=False, xgap=3, ygap=3,
                              colorscale=[[0, "#cde2fb"], [1, "#0d366b"]], hovertemplate="Actual %{y}, predicted %{x}: %{z:,}<extra></extra>"))
    for i in range(2):
        for j in range(2):
            cm.add_annotation(x=j, y=i, text=f"{z[i][j]:,}", showarrow=False, font=dict(size=18, color="white" if z[i][j] > max(map(max, z)) * 0.5 else INK))
    style(cm, 340)
    cm.update_xaxes(title="Predicted", showgrid=False)
    cm.update_yaxes(title="Actual", showgrid=False, autorange="reversed")
    top = IMPORTANCE.head(10).iloc[::-1]
    imp = go.Figure(go.Bar(y=top["feature"], x=top["auc_drop"], orientation="h", marker_color=BLUE, cliponaxis=False,
                           hovertemplate="%{y}<br>AUC drop: %{x:.3f}<extra></extra>"))
    style(imp, 340, horizontal=True)
    imp.update_xaxes(title="Drop in ROC-AUC when shuffled")
    imp.update_yaxes(showgrid=False)
    imp.update_layout(margin=dict(l=150, r=16, t=12, b=44))
    return roc, mod, cm, imp


@app.callback(Output("pred-kpis", "children"), Output("g-risk", "figure"), Output("g-cal", "figure"),
              Output("pred-table", "data"), Output("pred-table", "columns"), *FILTERS)
def pred_results(start, end, hoods, types):
    t = data.filter_df(TEST, start, end, hoods or None, types or [])
    cols = [{"name": n, "id": n} for n in ("Appointment", "Date", "Neighbourhood", "Age", "Waiting days", "Probability (%)", "Risk", "Outcome")]
    if t.empty:
        return [tile("Test appointments", "–")], empty_fig(), empty_fig(), [], cols
    act = 100 * t["actual_no_show"].mean()
    flagged = t["predicted_no_show"].mean() * 100
    tiles = [tile("Scored appointments", f"{len(t):,}", "From the held-out test set"),
             tile("Average predicted risk", f"{100 * t['probability'].mean():.1f}%"),
             tile("Actual no-show rate", f"{act:.1f}%"),
             tile("Flagged for reminder", f"{flagged:.0f}%", "Probability above the decision threshold")]
    g = t.groupby("risk_level").agg(n=("actual_no_show", "size"), rate=("actual_no_show", "mean")).reindex(RISK_ORDER).dropna()
    g["rate"] *= 100
    risk = go.Figure(go.Bar(x=g.index, y=g["rate"], marker_color=[RISK_COLOR[i] for i in g.index], cliponaxis=False,
                            text=g["rate"].round(1).astype(str) + "%", textposition="outside", customdata=g["n"],
                            hovertemplate="%{x} risk<br>Actual no-show rate: %{y:.1f}%<br>Appointments: %{customdata:,}<extra></extra>"))
    add_ref(risk, act, f"Selection {act:.1f}%")
    style(risk, 320)
    risk.update_yaxes(title="Actual no-show rate (%)", range=[0, max(g["rate"].max() * 1.25, 5)])
    t = t.assign(bucket=pd.cut(t["probability"], [0, .1, .2, .3, .4, .5, 1.0], include_lowest=True))
    cb = t.groupby("bucket", observed=True).agg(n=("actual_no_show", "size"), pred=("probability", "mean"),
                                                act=("actual_no_show", "mean")).reset_index()
    cb = cb[cb["n"] >= 30]
    cal = go.Figure([
        go.Scatter(x=cb["pred"] * 100, y=cb["act"] * 100, mode="lines+markers", name="Actual", line=dict(color=ORANGE, width=2),
                   marker=dict(size=9, line=dict(color=SURFACE, width=2)), customdata=cb["n"],
                   hovertemplate="Predicted %{x:.1f}%<br>Actual %{y:.1f}%<br>Appointments: %{customdata:,}<extra></extra>"),
        go.Scatter(x=[0, 70], y=[0, 70], mode="lines", name="Perfect calibration", line=dict(color=INK2, dash="dash", width=1), hoverinfo="skip")])
    style(cal, 320, legend=True)
    cal.update_xaxes(title="Average predicted probability (%)", showgrid=True)
    cal.update_yaxes(title="Actual no-show rate (%)")
    top = t.sort_values("probability", ascending=False).head(15)
    rows = [{"Appointment": int(r.AppointmentID), "Date": r.date.strftime("%d %b %Y"), "Neighbourhood": r.neighbourhood, "Age": int(r.age),
             "Waiting days": int(r.wait_days), "Probability (%)": round(100 * r.probability, 1), "Risk": r.risk_level,
             "Outcome": "No-show" if r.actual_no_show == 1 else "Attended"} for r in top.itertuples()]
    return tiles, risk, cal, rows, cols


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 8050)), debug=False)
