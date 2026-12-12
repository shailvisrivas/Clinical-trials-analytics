import json
from collections import Counter

def get(d, path, default=None):
    """Safely walk a nested dict using a dotted path."""
    for key in path.split("."):
        if not isinstance(d, dict):
            return default
        d = d.get(key, default)
    return d

FIELDS = {
    "nct_id": "protocolSection.identificationModule.nctId",
    "title": "protocolSection.identificationModule.briefTitle",
    "status": "protocolSection.statusModule.overallStatus",
    "start_date": "protocolSection.statusModule.startDateStruct.date",
    "completion_date": "protocolSection.statusModule.completionDateStruct.date",
    "sponsor": "protocolSection.sponsorCollaboratorsModule.leadSponsor.name",
    "sponsor_class": "protocolSection.sponsorCollaboratorsModule.leadSponsor.class",
    "conditions": "protocolSection.conditionsModule.conditions",
    "study_type": "protocolSection.designModule.studyType",
    "phases": "protocolSection.designModule.phases",
    "enrollment": "protocolSection.designModule.enrollmentInfo.count",
    "locations": "protocolSection.contactsLocationsModule.locations",
}

missing = Counter()
total = 0
first = None

with open("data/raw/studies.jsonl", encoding="utf-8") as f:
    for line in f:
        study = json.loads(line)
        total += 1
        if first is None:
            first = study
        for name, path in FIELDS.items():
            if get(study, path) in (None, [], ""):
                missing[name] += 1

print("Top-level keys:", list(first.keys()))
print("protocolSection modules:", list(first["protocolSection"].keys()))

print("\nExample values from the first study:")
for name, path in FIELDS.items():
    value = get(first, path)
    print(f"  {name}: {str(value)[:100]}")

print(f"\nMissing values out of {total} studies:")
for name in FIELDS:
    print(f"  {name}: {missing[name]} ({missing[name] / total:.1%})")