"""
run_pipeline.py - run the whole pipeline: extract -> clean -> load -> checks -> export.

Usage:
    python run_pipeline.py                  # full run, pulls fresh data from the API
    python run_pipeline.py --skip-extract   # reuse data/raw/studies.jsonl
"""
import sys
import time

from extract import extract
from clean import clean
from load import load
from checks import run_checks
from export_bi import export_bi


def run_step(name, func):
    start = time.time()
    print(f"\n=== {name} ===")
    func()
    print(f"({name} took {time.time() - start:.1f}s)")


def main():
    if "--skip-extract" in sys.argv:
        print("Skipping extract, using existing data/raw/studies.jsonl")
    else:
        run_step("1. Extract", extract)
    run_step("2. Clean", clean)
    run_step("3. Load", load)
    run_step("4. Quality checks", run_checks)
    run_step("5. Export for Power BI", export_bi)
    print("\nPipeline finished.")


if __name__ == "__main__":
    main()