"""
load.py - load the clean CSVs into a SQLite database with an explicit schema.

Reads  data/clean/*.csv
Writes data/trials.db
"""
import sqlite3
from pathlib import Path

import pandas as pd

CLEAN_DIR = Path("data/clean")
DB_FILE = Path("data/trials.db")

# Map broad MeSH disease categories to therapeutic areas.
# A trial can sit under several categories, so each trial gets ONE primary area:
# the matching row with the lowest priority number wins.
AREA_MAP = [
    # (MeSH term, therapeutic area, priority)
    ("Neoplasms", "Oncology", 1),
    ("Infections", "Infectious disease", 2),
    ("Cardiovascular Diseases", "Cardiovascular", 3),
    ("Mental Disorders", "Mental health", 4),
    ("Nervous System Diseases", "Neurology", 5),
    ("Nutritional and Metabolic Diseases", "Metabolic / endocrine", 6),
    ("Endocrine System Diseases", "Metabolic / endocrine", 6),
    ("Respiratory Tract Diseases", "Respiratory", 7),
    ("Digestive System Diseases", "Gastrointestinal", 8),
    ("Immune System Diseases", "Immunology", 9),
    ("Hemic and Lymphatic Diseases", "Haematology", 10),
    ("Musculoskeletal Diseases", "Musculoskeletal", 11),
    ("Male Urogenital Diseases", "Urogenital / pregnancy", 12),
    ("Female Urogenital Diseases and Pregnancy Complications", "Urogenital / pregnancy", 12),
    ("Urogenital Diseases", "Urogenital / pregnancy", 12),
    ("Eye Diseases", "Ophthalmology", 13),
    ("Skin and Connective Tissue Diseases", "Dermatology / connective tissue", 14),
    ("Otorhinolaryngologic Diseases", "ENT", 15),
    ("Stomatognathic Diseases", "Oral / dental", 16),
    ("Wounds and Injuries", "Injury", 17),
    ("Congenital, Hereditary, and Neonatal Diseases and Abnormalities", "Congenital / genetic", 18),
    # catch-alls: only used when a trial matched none of the disease areas above
    ("Behavior", "Behaviour / lifestyle", 19),
    ("Pathological Conditions, Signs and Symptoms", "Symptoms / general conditions", 20),
]

SCHEMA = """
DROP VIEW IF EXISTS study_primary_area;
DROP VIEW IF EXISTS study_areas;
DROP TABLE IF EXISTS study_mesh_terms;
DROP TABLE IF EXISTS study_countries;
DROP TABLE IF EXISTS study_conditions;
DROP TABLE IF EXISTS studies;
DROP TABLE IF EXISTS area_map;

CREATE TABLE studies (
    nct_id               TEXT PRIMARY KEY,
    title                TEXT,
    status               TEXT NOT NULL,
    start_date           TEXT,      -- ISO 'YYYY-MM-DD' (SQLite has no date type)
    completion_date      TEXT,
    completion_date_type TEXT,      -- ACTUAL or ESTIMATED
    sponsor              TEXT,      -- name as registered
    sponsor_group        TEXT,      -- parent-company group (see clean.py)
    sponsor_class        TEXT,
    study_type           TEXT,
    phase                TEXT,
    enrollment           INTEGER,
    has_results          INTEGER,
    start_year           INTEGER
);

CREATE TABLE study_conditions (
    nct_id    TEXT NOT NULL REFERENCES studies(nct_id),
    condition TEXT NOT NULL,
    PRIMARY KEY (nct_id, condition)
);

CREATE TABLE study_countries (
    nct_id  TEXT NOT NULL REFERENCES studies(nct_id),
    country TEXT NOT NULL,
    PRIMARY KEY (nct_id, country)
);

CREATE TABLE study_mesh_terms (
    nct_id TEXT NOT NULL REFERENCES studies(nct_id),
    term   TEXT NOT NULL,
    source TEXT NOT NULL,           -- 'mesh' = the condition, 'ancestor' = broader category
    PRIMARY KEY (nct_id, term, source)
);

CREATE TABLE area_map (
    term     TEXT PRIMARY KEY,      -- MeSH term
    area     TEXT NOT NULL,         -- therapeutic area
    priority INTEGER NOT NULL       -- lower number wins when a trial matches several
);

CREATE INDEX idx_studies_status ON studies(status);
CREATE INDEX idx_studies_sponsor ON studies(sponsor);
CREATE INDEX idx_studies_sponsor_group ON studies(sponsor_group);
CREATE INDEX idx_studies_phase ON studies(phase);
CREATE INDEX idx_studies_start_year ON studies(start_year);
CREATE INDEX idx_conditions_condition ON study_conditions(condition);
CREATE INDEX idx_countries_country ON study_countries(country);
CREATE INDEX idx_mesh_term ON study_mesh_terms(term);

-- One primary therapeutic area per trial (so counts add up to the number of trials).
-- Trials with no MeSH terms fall back to 'Healthy volunteers' or 'Not classified'.
CREATE VIEW study_primary_area AS
SELECT s.nct_id,
       COALESCE(
           (SELECT m.area
            FROM study_mesh_terms t
            JOIN area_map m ON m.term = t.term
            WHERE t.nct_id = s.nct_id
            ORDER BY m.priority
            LIMIT 1),
           CASE
               WHEN EXISTS (SELECT 1 FROM study_conditions c
                            WHERE c.nct_id = s.nct_id
                              AND LOWER(c.condition) LIKE 'healthy%')
                   THEN 'Healthy volunteers'
               ELSE 'Not classified'
           END
       ) AS therapeutic_area
FROM studies s;
"""


def read_clean(filename):
    df = pd.read_csv(CLEAN_DIR / filename)
    # turn NaN into None so SQLite stores a proper NULL
    return df.astype(object).where(df.notna(), None)


def load():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)

    # parent table first, then the tables that reference it
    for table, filename in [
        ("studies", "studies.csv"),
        ("study_conditions", "study_conditions.csv"),
        ("study_countries", "study_countries.csv"),
        ("study_mesh_terms", "study_mesh_terms.csv"),
    ]:
        df = read_clean(filename)
        df.to_sql(table, conn, if_exists="append", index=False)
        print(f"{table}: {len(df)} rows loaded")

    conn.executemany("INSERT INTO area_map (term, area, priority) VALUES (?, ?, ?)", AREA_MAP)
    print(f"area_map: {len(AREA_MAP)} rows loaded")

    conn.commit()
    conn.close()
    print(f"Database written to {DB_FILE}")


if __name__ == "__main__":
    load()