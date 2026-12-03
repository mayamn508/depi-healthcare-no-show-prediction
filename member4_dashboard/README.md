# Member 4: Dashboard & Integration

Interactive Dash (Plotly) dashboard for the Healthcare Appointment No-Show project. It combines:

| Member | What is used | Where |
|---|---|---|
| Member 1 (SQL) | The SQLite database and its `v_appointments_full` view | `data/healthcare_appointments.db`, `data.py` |
| Member 2 (EDA) | Age groups, waiting-time groups, and the EDA findings and correlation matrix, recomputed live on the current filters | `data.py`, "EDA insights" tab |
| Member 3 (ML) | `predict_no_show()`, the saved model, metrics and test-set predictions | `ml/`, "Prediction" tab |

## Run
Python 3.12 or newer (tested on 3.13).
```bash
pip install -r requirements.txt
python app.py            # then open http://127.0.0.1:8050
```
Windows: double-click `run_dashboard.bat`. Linux/Mac: `./run_dashboard.sh`. Another port: `PORT=8060 python app.py`.

If loading the model fails with a scikit-learn version error, install the exact versions from `requirements.txt` (the model file is tied to scikit-learn 1.9.1), or ask Member 3 to re-run `train_models.py` on your machine and replace `ml/outputs/`.

## What the dashboard shows
**Filters (top, apply to every tab):** appointment date range, location (multi-select neighbourhoods), appointment type, and a reset button.

| Tab | Contents |
|---|---|
| Overview | Total appointments, No-Show Rate, Attendance Rate, no-show count, unique patients; daily appointments; daily no-show rate trend; no-show rate by weekday |
| Patients & appointments | No-show rate by age group, gender, appointment type (waiting time), health and social factors (scholarship, hypertension, diabetes, alcoholism, disability), and SMS reminders within each waiting-time group |
| Geography | Top 15 neighbourhoods (by rate or volume, minimum-size slider), volume vs rate scatter, sortable table of all neighbourhoods |
| EDA insights | Key findings from Member 2's analysis and a correlation heatmap |
| Prediction | Live predictor for one appointment; model performance (ROC, comparison, confusion matrix, feature importance); results on the test set (risk levels, calibration, highest-risk appointments), which follow the filters |

## Things to know (put these in the report)
- **Appointment type** does not exist in the source data. It is derived from booking lead time (Same-day, Short notice 1-7 days, Planned 8-30, Long lead 31+). The filter is labelled accordingly.
- **Geographic patterns** are rankings, not a map: the data has neighbourhood names but no coordinates. A map needs geocoding.
- **Prediction Results** use the held-out test set (22,080 appointments), so the totals there are smaller than on other tabs.
- The model is a screening tool (precision about 32%). Probabilities are limited to 1%-80%.
- The dashboard colours: orange = no-show, blue = attended or volume; the risk levels use a blue scale and are always labelled.

## Tests
```bash
python tests/test_data.py          # fast: numbers, filters, prediction function (no browser)
python app.py &                    # then, optional full click-through:
pip install playwright && playwright install chromium
python tests/e2e_browser.py        # filters, tabs, predictor, empty selection, invalid input
```
Screenshots of every tab are in `docs/screenshots/`.

## Files
`app.py` (layout and callbacks) · `data.py` (loading, filters, KPIs) · `assets/style.css` · `ml/` (Member 3's code and model) · `data/` (Member 1's database) · `tests/` · `docs/screenshots/`
