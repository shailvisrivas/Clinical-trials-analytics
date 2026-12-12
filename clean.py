"""
clean.py - flatten the raw ClinicalTrials.gov JSON into clean tables.

Reads  data/raw/studies.jsonl
Writes data/clean/studies.csv, study_conditions.csv, study_countries.csv,
       study_mesh_terms.csv
"""
import json
from pathlib import Path

import pandas as pd

RAW_FILE = Path("data/raw/studies.jsonl")
CLEAN_DIR = Path("data/clean")

# Group sponsor name variants under one parent company.
# The original name stays in `sponsor`; the grouped name goes in `sponsor_group`.
# First match wins, so order matters. Match is on the lowercase start of the name.
SPONSOR_PREFIXES = [
    ("emd serono", "Merck KGaA"),
    ("merck kgaa", "Merck KGaA"),
    ("merck sharp", "Merck & Co."),
    ("wyeth is now a wholly owned subsidiary of pfizer", "Pfizer"),
    ("pfizer", "Pfizer"),
    ("abbvie", "AbbVie"),
    ("abbott", "Abbott"),
    ("janssen", "Johnson & Johnson"),
    ("johnson & johnson", "Johnson & Johnson"),
    ("novartis", "Novartis"),
    ("sanofi", "Sanofi"),
    ("astellas", "Astellas"),
    ("celgene", "Celgene"),
    ("eisai", "Eisai"),
    ("eli lilly", "Eli Lilly"),
    ("medtronic", "Medtronic"),
    ("mylan", "Mylan"),
    ("novo nordisk", "Novo Nordisk"),
    ("otsuka", "Otsuka"),
    ("taisho", "Taisho"),
    ("teva", "Teva"),
    ("ucb", "UCB"),
    ("zai lab", "Zai Lab"),
    ("zimmer", "Zimmer Biomet"),
    ("boston scientific", "Boston Scientific"),
    ("hoffmann-la roche", "Roche"),
    ("chia tai tianqing", "Chia Tai Tianqing"),
    ("cspc", "CSPC"),
    ("qilu pharmaceutical", "Qilu Pharmaceutical"),
]


def get(d, path, default=None):
    """Safely walk a nested dict using a dotted path."""
    for key in path.split("."):
        if not isinstance(d, dict):
            return default
        d = d.get(key, default)
    return d


def parse_date(value):
    """API dates look like '2002-11' or '2002-11-05'. Unparseable -> NaT."""
    if not value:
        return pd.NaT
    return pd.to_datetime(value, errors="coerce")


def sponsor_group(name):
    """Map a sponsor name to its parent-company group (or keep it as is)."""
    if not isinstance(name, str):
        return name
    lowered = name.lower()
    for prefix, group in SPONSOR_PREFIXES:
        if lowered.startswith(prefix):
            return group
    return name


def clean():
    studies, conditions, countries, mesh_terms = [], [], [], []

    with RAW_FILE.open(encoding="utf-8") as f:
        for line in f:
            s = json.loads(line)
            p = "protocolSection."
            nct_id = get(s, p + "identificationModule.nctId")
            phases = get(s, p + "designModule.phases") or []

            studies.append({
                "nct_id": nct_id,
                "title": get(s, p + "identificationModule.briefTitle"),
                "status": get(s, p + "statusModule.overallStatus"),
                "start_date": parse_date(get(s, p + "statusModule.startDateStruct.date")),
                "completion_date": parse_date(get(s, p + "statusModule.completionDateStruct.date")),
                "completion_date_type": get(s, p + "statusModule.completionDateStruct.type"),
                "sponsor": get(s, p + "sponsorCollaboratorsModule.leadSponsor.name"),
                "sponsor_class": get(s, p + "sponsorCollaboratorsModule.leadSponsor.class"),
                "study_type": get(s, p + "designModule.studyType"),
                "phase": "/".join(phases) if phases else None,
                "enrollment": get(s, p + "designModule.enrollmentInfo.count"),
                "has_results": s.get("hasResults"),
            })

            for cond in get(s, p + "conditionsModule.conditions") or []:
                conditions.append({"nct_id": nct_id, "condition": cond.strip()})

            locations = get(s, p + "contactsLocationsModule.locations") or []
            # a trial with 40 US sites should count once for the US, not 40 times
            for country in {loc.get("country") for loc in locations if loc.get("country")}:
                countries.append({"nct_id": nct_id, "country": country})

            # MeSH disease terms the API attaches to each trial:
            # 'mesh' = the condition itself, 'ancestor' = broader categories above it
            browse = get(s, "derivedSection.conditionBrowseModule") or {}
            for m in browse.get("meshes") or []:
                mesh_terms.append({"nct_id": nct_id, "term": m.get("term"), "source": "mesh"})
            for a in browse.get("ancestors") or []:
                mesh_terms.append({"nct_id": nct_id, "term": a.get("term"), "source": "ancestor"})

    studies_df = pd.DataFrame(studies).drop_duplicates(subset="nct_id")
    conditions_df = pd.DataFrame(conditions).drop_duplicates()
    countries_df = pd.DataFrame(countries).drop_duplicates()
    mesh_df = (
        pd.DataFrame(mesh_terms, columns=["nct_id", "term", "source"])
        .dropna(subset=["term"])
        .drop_duplicates()
    )

    # ---- light cleaning ----
    studies_df["sponsor"] = studies_df["sponsor"].str.strip()
    studies_df["sponsor_group"] = studies_df["sponsor"].map(sponsor_group)
    studies_df["enrollment"] = pd.to_numeric(studies_df["enrollment"], errors="coerce").astype("Int64")
    studies_df["start_year"] = studies_df["start_date"].dt.year.astype("Int64")

    # the API uses "NA" for non-drug interventional trials;
    # non-interventional studies have no phase at all
    studies_df["phase"] = studies_df["phase"].replace("NA", "Not applicable")
    studies_df["phase"] = studies_df["phase"].fillna(
        studies_df["study_type"].map(
            lambda t: "Unknown" if (t == "INTERVENTIONAL" or pd.isna(t)) else "Not applicable"
        )
    )

    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    studies_df.to_csv(CLEAN_DIR / "studies.csv", index=False)
    conditions_df.to_csv(CLEAN_DIR / "study_conditions.csv", index=False)
    countries_df.to_csv(CLEAN_DIR / "study_countries.csv", index=False)
    mesh_df.to_csv(CLEAN_DIR / "study_mesh_terms.csv", index=False)

    print(f"studies: {len(studies_df)} rows")
    print(f"study_conditions: {len(conditions_df)} rows")
    print(f"study_countries: {len(countries_df)} rows")
    print(f"study_mesh_terms: {len(mesh_df)} rows")

    with_mesh = mesh_df["nct_id"].nunique()
    print(f"\nTrials with MeSH condition terms: {with_mesh} of {len(studies_df)} "
          f"({with_mesh / len(studies_df):.1%})")

    print("\nStatus counts:")
    print(studies_df["status"].value_counts())

    print("\nPhase counts:")
    print(studies_df["phase"].value_counts())

    print("\nTop 10 industry sponsor groups:")
    industry = studies_df[studies_df["sponsor_class"] == "INDUSTRY"]
    print(industry["sponsor_group"].value_counts().head(10))

    print("\nCompletion date type:")
    print(studies_df["completion_date_type"].value_counts(dropna=False))


if __name__ == "__main__":
    clean()