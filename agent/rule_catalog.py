"""Load and validate the versioned research rule catalog."""
from pathlib import Path
import json
BASE=Path(__file__).resolve().parents[1]/"knowledge"/"catalog"
def load_catalog():
    records=[]
    for path in sorted(BASE.glob("*.json")):
        data=json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data,dict) or not isinstance(data.get("rules"),list):
            raise ValueError(f"Invalid catalog file: {path.name}")
        records.extend(data["rules"])
    ids=[r["id"] for r in records]
    if len(ids)!=len(set(ids)): raise ValueError("Duplicate rule IDs")
    return records
def catalog_summary():
    rules=load_catalog()
    from collections import Counter
    counts=Counter(r["domain"] for r in rules)
    return {"total_rules":len(rules),"by_domain":dict(sorted(counts.items()))}
