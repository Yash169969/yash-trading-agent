import csv
from pathlib import Path

FIELDS = ["date", "symbol", "strategy", "signal", "entry", "stop_loss",
          "target", "quantity", "planned_risk", "status", "pnl"]


def append_record(path, record):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    exists = path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        if not exists:
            writer.writeheader()
        writer.writerow({field: record.get(field, "") for field in FIELDS})
