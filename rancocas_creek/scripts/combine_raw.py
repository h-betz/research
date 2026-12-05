#!/usr/bin/env python3
"""Combine the raw USGS time-series files into one CSV each for level and volume.

This is the first step of the pipeline. Rows are sorted by time and values are
copied unchanged. The combined files are treated as sources of truth, so one
that already exists is left alone; delete it yourself to rebuild it.
"""

import csv
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def combine(kind):
    output = DATA_DIR / "processed" / kind / "primary-time-series-2015-2022.csv"
    if output.exists():
        print(f"{kind}: already exists, left unchanged: {output}")
        return

    sources = sorted((DATA_DIR / "raw" / kind).glob("primary-time-series-*.csv"))
    if not sources:
        raise SystemExit(f"No raw {kind} files found in {DATA_DIR / 'raw' / kind}")

    rows = []
    columns = None
    for path in sources:
        with path.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if columns and reader.fieldnames != columns:
                raise SystemExit(f"Columns differ from the other files: {path}")
            columns = reader.fieldnames
            rows.extend(reader)

    if len({datetime.fromisoformat(row["time"]) for row in rows}) != len(rows):
        raise SystemExit(f"Duplicate timestamps in the raw {kind} files")
    rows.sort(key=lambda row: datetime.fromisoformat(row["time"]))

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", newline="") as f:
        writer = csv.DictWriter(f, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{kind}: {len(sources)} files, {len(rows)} rows -> {output}")


def main():
    for kind in ("level", "volume"):
        combine(kind)


if __name__ == "__main__":
    main()
