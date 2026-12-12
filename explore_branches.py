"""
explore_branches.py - check whether the raw data already contains the API's
own disease categories (MeSH "browse branches") for each trial.

Run from the project root:
    python explore_branches.py
"""
import json
from collections import Counter

RAW_FILE = "data/raw/studies.jsonl"

branch_counts = Counter()
with_branches = 0
total = 0
example = None

with open(RAW_FILE, encoding="utf-8") as f:
    for line in f:
        study = json.loads(line)
        total += 1
        module = (study.get("derivedSection") or {}).get("conditionBrowseModule") or {}
        branches = module.get("browseBranches") or []
        if branches:
            with_branches += 1
            if example is None:
                example = module
        for branch in branches:
            branch_counts[branch.get("name")] += 1

print(f"Studies with disease-category branches: {with_branches} of {total} ({with_branches / total:.1%})")

print("\nExample conditionBrowseModule (first 1500 characters):")
print(json.dumps(example, indent=2)[:1500])

print("\nBranch counts (one trial can have several):")
for name, n in branch_counts.most_common():
    print(f"  {name}: {n}")