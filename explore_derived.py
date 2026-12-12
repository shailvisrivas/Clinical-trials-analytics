"""
explore_derived.py - see what the raw data's derivedSection actually contains.

Run from the project root:
    python explore_derived.py
"""
import json
from collections import Counter

RAW_FILE = "data/raw/studies.jsonl"

derived_keys = Counter()
module_keys = Counter()
example_derived = None
example_module = None

with open(RAW_FILE, encoding="utf-8") as f:
    for line in f:
        study = json.loads(line)
        derived = study.get("derivedSection") or {}
        derived_keys.update(derived.keys())
        if example_derived is None and derived:
            example_derived = derived

        module = derived.get("conditionBrowseModule")
        if module:
            module_keys.update(module.keys())
            if example_module is None:
                example_module = module

print("Keys inside derivedSection (number of studies with each):")
for key, n in derived_keys.items():
    print(f"  {key}: {n}")

print("\nKeys inside conditionBrowseModule (number of studies with each):")
for key, n in module_keys.items():
    print(f"  {key}: {n}")

print("\nExample derivedSection (first 1200 characters):")
print(json.dumps(example_derived, indent=2)[:1200])

print("\nExample conditionBrowseModule (first 1200 characters):")
print(json.dumps(example_module, indent=2)[:1200])