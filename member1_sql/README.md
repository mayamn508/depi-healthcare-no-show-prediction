# Member 1 — Data & SQL Engineer deliverable

Healthcare Appointment & No-Show Prediction. Database built from `KaggleV2-May-2016.csv` (110,527 raw rows).

## Files
| File | Purpose |
|---|---|
| `01_schema.sql` | CREATE TABLE / keys / constraints / indexes / view (physical schema) |
| `build_db.py` | Loads the CSV into the DB (cleaning rules inside) |
| `02_analysis_queries.sql` | 16 analysis queries (totals, rates, trends, window functions, integrity checks) |
| `run_queries.py` | Runs all queries and writes `query_results.md` |
| `03_full_dump_with_inserts.sql` | Full SQL script with all INSERT statements (reload: `sqlite3 new.db < file`) |
| `schema_design.md` | Logical vs physical design, normalization reasoning |
| `dfd_context.png`, `dfd_level1.png` (+ `.mmd`) | Data Flow Diagrams: Context (Level 0) and Level 1 |
| `data_dictionary.md` | Every column, type, meaning and quality note |
| `erd.png`, `erd.mmd` | ERD diagram (Mermaid source included) |
| `healthcare_appointments.db` | Ready SQLite database for Members 2, 3, 4 |

## Rebuild (Python 3 + pandas)
```bash
python3 build_db.py data/raw/KaggleV2-May-2016.csv 01_schema.sql healthcare_appointments.db
python3 run_queries.py healthcare_appointments.db 02_analysis_queries.sql query_results.md
```

## Using the DB from Python
```python
import sqlite3, pandas as pd
con = sqlite3.connect("healthcare_appointments.db")
df = pd.read_sql("SELECT * FROM v_appointments_full", con)   # flat table, 110,521 rows
```

## Key facts (clean DB)
- 110,521 appointments · 22,314 no-shows · **20.19% no-show** · 79.81% attendance
- 62,298 patients · 81 locations · 6 rows rejected (see `data_quality_rejects`)

## Open points to decide as a team
1. **Appointment Types** do not exist in the source. They are derived from lead time (0 / 1–7 / 8–30 / 31+ days). Write this clearly in the report, or agree with the supervisor on another approach.
2. **Locations** have no lat/long. A map needs geocoding of the 81 neighbourhoods (Member 4).
3. Queries use the same age groups and the same min-100-appointments neighbourhood rule as Member 2's notebook, and results were checked equal.
4. Age > 100 (7 rows) was kept; Member 2/3 may treat these as outliers.
5. The SQL is SQLite syntax. For PostgreSQL: replace `strftime` with `to_char/extract` and check `INTEGER PRIMARY KEY`.
