"""
export_bi.py - export flat CSV files from the SQLite database for Power BI.

Reads  data/trials.db
Writes dashboard/data/trials.csv          (one row per trial)
       dashboard/data/trial_countries.csv (one row per trial and country)
"""
import sqlite3
from pathlib import Path

import pandas as pd

DB_FILE = Path("data/trials.db")
OUT_DIR = Path("dashboard/data")

TRIALS_SQL = """
SELECT s.nct_id,
       s.title,
       s.status,
       CASE
           WHEN s.status = 'COMPLETED'  THEN 'Completed'
           WHEN s.status = 'TERMINATED' THEN 'Terminated'
           WHEN s.status = 'WITHDRAWN'  THEN 'Withdrawn'
           WHEN s.status IN ('RECRUITING', 'NOT_YET_RECRUITING',
                             'ACTIVE_NOT_RECRUITING', 'ENROLLING_BY_INVITATION')
               THEN 'Ongoing or planned'
           WHEN s.status = 'UNKNOWN' THEN 'Unknown status'
           ELSE 'Other'
       END AS status_group,
       s.start_date,
       s.start_year,
       CASE WHEN s.start_date > date('now') THEN 1 ELSE 0 END AS start_is_future,
       s.completion_date,
       s.completion_date_type,
       -- duration only for completed trials with real (ACTUAL) dates
       CASE
           WHEN s.status = 'COMPLETED'
            AND s.completion_date_type = 'ACTUAL'
            AND s.start_date IS NOT NULL
           THEN ROUND((julianday(s.completion_date) - julianday(s.start_date)) / 365.25, 2)
       END AS duration_years,
       s.sponsor,
       s.sponsor_group,
       s.sponsor_class,
       CASE WHEN s.sponsor_class = 'INDUSTRY' THEN 'Industry' ELSE 'Non-industry' END AS sponsor_type,
       s.study_type,
       s.phase,
       s.enrollment,
       s.has_results,
       a.therapeutic_area
FROM studies s
JOIN study_primary_area a ON a.nct_id = s.nct_id
ORDER BY s.nct_id
"""

COUNTRIES_SQL = "SELECT nct_id, country FROM study_countries ORDER BY nct_id, country"


def export_bi():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_FILE)

    trials = pd.read_sql_query(TRIALS_SQL, conn)
    countries = pd.read_sql_query(COUNTRIES_SQL, conn)
    conn.close()

    # utf-8-sig so Power BI / Excel read accented names (e.g. Türkiye) correctly
    trials.to_csv(OUT_DIR / "trials.csv", index=False, encoding="utf-8-sig")
    countries.to_csv(OUT_DIR / "trial_countries.csv", index=False, encoding="utf-8-sig")

    print(f"trials.csv: {len(trials)} rows")
    print(f"trial_countries.csv: {len(countries)} rows")
    print(f"Files written to {OUT_DIR}")


if __name__ == "__main__":
    export_bi()