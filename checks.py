import sqlite3
import sys

DB_FILE = "data/trials.db"

CHECKS = [
    ("Duplicate nct_id in studies",
     "SELECT COUNT(*) - COUNT(DISTINCT nct_id) FROM studies", "FAIL"),
    ("Missing status",
     "SELECT COUNT(*) FROM studies WHERE status IS NULL", "FAIL"),
    ("Orphan rows in study_conditions",
     """SELECT COUNT(*) FROM study_conditions c
        LEFT JOIN studies s ON s.nct_id = c.nct_id WHERE s.nct_id IS NULL""", "FAIL"),
    ("Orphan rows in study_countries",
     """SELECT COUNT(*) FROM study_countries c
        LEFT JOIN studies s ON s.nct_id = c.nct_id WHERE s.nct_id IS NULL""", "FAIL"),
    ("Negative enrollment",
     "SELECT COUNT(*) FROM studies WHERE enrollment < 0", "FAIL"),
    ("Studies with no start date",
     "SELECT COUNT(*) FROM studies WHERE start_date IS NULL", "WARN"),
    ("Completion date before start date",
     "SELECT COUNT(*) FROM studies WHERE completion_date < start_date", "WARN"),
    ("Completion date present but no ACTUAL/ESTIMATED label",
     """SELECT COUNT(*) FROM studies
        WHERE completion_date IS NOT NULL AND completion_date_type IS NULL""", "WARN"),
    ("ACTUAL completion date in the future",
     """SELECT COUNT(*) FROM studies
        WHERE completion_date_type = 'ACTUAL' AND completion_date > date('now')""", "WARN"),
]


def run_checks():
    conn = sqlite3.connect(DB_FILE)
    failed = False

    print("Row counts:")
    for table in ("studies", "study_conditions", "study_countries"):
        n = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table}: {n}")

    print("\nQuality checks:")
    for name, sql, severity in CHECKS:
        bad = conn.execute(sql).fetchone()[0]
        status = "PASS" if bad == 0 else severity
        print(f"  [{status}] {name}: {bad}")
        if bad > 0 and severity == "FAIL":
            failed = True

    conn.close()
    if failed:
        print("\nOne or more FAIL checks. Fix the data before using it.")
        sys.exit(1)
    print("\nNo blocking failures.")


if __name__ == "__main__":
    run_checks()