"""
extract.py - Day 1 of the Clinical Trials Analytics project.

Pulls raw study records from the ClinicalTrials.gov API (v2) and saves them
untouched as JSON Lines (one study per line) in data/raw/studies.jsonl.

Run from the project root:
    python src/extract.py
"""
import json
import time
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://clinicaltrials.gov/api/v2/studies"
PAGE_SIZE = 1000        # the API's maximum page size
MAX_STUDIES = 5000      # start small to test; raise to 20000 once it works
OUT_FILE = Path("data/raw/studies.jsonl")


def make_session() -> requests.Session:
    """A requests session that retries on rate limits and server errors."""
    session = requests.Session()
    retry = Retry(
        total=5,
        backoff_factor=1,  # waits 1s, 2s, 4s... between retries
        status_forcelist=[429, 500, 502, 503, 504],
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers.update({"User-Agent": "clinical-trials-analytics-student-project"})
    return session


def extract() -> None:
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    session = make_session()

    params = {"pageSize": PAGE_SIZE, "countTotal": "true", "format": "json"}
    saved = 0
    page = 0

    with OUT_FILE.open("w", encoding="utf-8") as f:
        while saved < MAX_STUDIES:
            response = session.get(BASE_URL, params=params, timeout=60)
            response.raise_for_status()
            data = response.json()

            if page == 0:
                print(f"Total studies on ClinicalTrials.gov: {data.get('totalCount')}")

            for study in data.get("studies", []):
                f.write(json.dumps(study) + "\n")
                saved += 1
                if saved >= MAX_STUDIES:
                    break

            page += 1
            print(f"Page {page}: {saved} studies saved so far")

            next_token = data.get("nextPageToken")
            if not next_token:
                break  # no more pages
            params["pageToken"] = next_token
            time.sleep(0.5)  # be polite to the API

    size_mb = OUT_FILE.stat().st_size / (1024 * 1024)
    print(f"Done. {saved} studies written to {OUT_FILE} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    extract()