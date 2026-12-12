# Clinical Trials Analytics: Pipeline and Dashboard

An end-to-end data project built on public clinical trial records from ClinicalTrials.gov. A Python pipeline pulls, cleans and validates the data, loads it into a SQLite database, and exports flat tables for a three-page Power BI dashboard.

**Tools:** Python (requests, pandas), SQLite, SQL (CTEs, window functions), Power BI (DAX)

## Business questions

1. Which disease areas and sponsors dominate clinical research?
2. How do trial outcomes differ by phase (termination rate, duration, enrollment)?
3. Where in the world are trials run, and where does India stand?
4. How reliable is the data, and what are its limits?

## Dashboard

| Overview | Sponsors and geography | Phases and outcomes |
|---|---|---|
| ![Overview](dashboard/Screenshots/page1_overview.png) | ![Sponsors](dashboard/Screenshots/page2_sponsors.png) | ![Phases](dashboard/Screenshots/page3_phases.png) |

The Power BI file is `dashboard/clinical_trials.pbix`.

## Pipeline

```
ClinicalTrials.gov API  ->  extract  ->  clean  ->  load  ->  quality checks  ->  export  ->  Power BI
                            raw JSONL    pandas     SQLite    9 checks            CSV
```

| Step | Script | What it does |
|---|---|---|
| Extract | `extract.py` | Pulls trial records from the API v2 with pagination and automatic retries; saves the raw JSON unchanged |
| Clean | `clean.py` | Flattens nested JSON into tables, parses partial dates, standardises phases, groups sponsor name variants under parent companies, extracts MeSH disease terms |
| Load | `load.py` | Creates the SQLite schema (primary and foreign keys, indexes) and loads the tables; defines a view that assigns each trial one therapeutic area |
| Checks | `checks.py` | Runs 9 data-quality checks. A failing check stops the pipeline; warnings are reported |
| Export | `export_bi.py` | Writes flat CSV files for Power BI |

Everything runs with one command: `python run_pipeline.py`.

## Data model

- `studies`: one row per trial (status, phase, sponsor, dates, enrollment)
- `study_conditions`: one row per trial and condition
- `study_countries`: one row per trial and country (a trial counts once per country)
- `study_mesh_terms`: MeSH disease terms attached to each trial by the registry
- `area_map`: maps broad MeSH categories to therapeutic areas
- `study_primary_area` (view): one therapeutic area per trial, chosen by a documented priority order

## Key findings (sample of 5,000 trials)

- **Disease areas:** oncology is the largest classified area at 873 trials (17.5%), followed by cardiovascular (9.3%) and mental health (7.5%).
- **Sponsors:** industry sponsors run 21.6% of trials. After consolidating name variants, Pfizer leads with 40 trials, ahead of Novartis (36) and GlaxoSmithKline (35). Merging names changed the ranking: Pfizer was third before.
- **Outcomes by phase:** Phase 2 has the highest termination rate (17.2%) against 7.4% for Phase 1. Termination rate is terminated / (completed + terminated) for interventional trials.
- **Duration:** median duration of completed trials is about 2.4 years for Phase 2, 2.2 for Phase 3 and 0.8 for Phase 1.
- **Enrollment:** the median Phase 3 trial enrolls about 212 people, against an average of 471. One trial with 1,000,000 participants distorts averages, so the dashboard uses medians.
- **Geography:** the United States leads with 1,631 trials, then China (477) and France (333). India is 29th with 48.

## SQL highlights

All 14 queries are in `sql/analysis.sql`. A few worth reading:

- **Q3:** late-phase trials per sponsor group
- **Q4:** termination rate by phase, with a minimum sample size
- **Q6:** top countries using `RANK() OVER`
- **Q10:** median trial duration by phase using window functions (SQLite has no `MEDIAN`)
- **Q11:** trials per therapeutic area through the `study_primary_area` view

## Data quality and limitations

- **The sample is not random.** It is the first 5,000 records the API returned, out of more than 600,000. Findings describe this sample, not all clinical trials.
- **Missing dates.** 50 trials have no start date and 67 have a completion date with no ACTUAL/ESTIMATED label. Duration uses only completed trials with actual dates.
- **Disease classification covers about 80% of trials.** The rest have no MeSH terms in the registry and appear as "Not classified" (19.7%) or "Healthy volunteers".
- **One area per trial.** A trial can match several MeSH categories; the first in a fixed priority order (oncology first) wins.
- **Sponsor groups are at parent-company level.** For example, "Johnson & Johnson" includes its vision care and consumer units, so industry is not the same as pharma.
- **Registration trends.** The rise in trial starts partly reflects registration requirements introduced in the mid-2000s, not only growth in trial activity.

## How to run

```powershell
python -m venv venv
venv\Scripts\activate
pip install requests pandas
python run_pipeline.py            # full run, pulls fresh data
python run_pipeline.py --skip-extract   # reuse data/raw/studies.jsonl
python query.py sql/analysis.sql  # run all analysis queries
```

Then open `dashboard/clinical_trials.pbix` in Power BI Desktop and refresh the data source to point at `dashboard/data/`.

## Possible next steps

- Store raw files in cloud storage and schedule the pipeline to run automatically
- Pull the full dataset with incremental loads
- Standardise sponsor names with a maintained mapping file instead of prefix rules