#!/usr/bin/env python3
"""Pair each rising-days level reading with the volume reading at the same time.

If every level reading has a volume reading with the same timestamp, the output
has a single "time" column. Otherwise it has separate "level_time" and
"volume_time" columns, and the volume columns are blank on unmatched rows.
Both input files are only read.
"""

import csv
from datetime import datetime
from pathlib import Path

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"
LEVEL = PROCESSED / "level" / "rising-days.csv"
VOLUME = PROCESSED / "volume" / "primary-time-series-2015-2022.csv"
OUTPUT = PROCESSED / "rising-days-level-volume.csv"


def read_rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def by_time(rows, path):
    """Index rows by instant, refusing duplicate timestamps."""
    index = {}
    for row in rows:
        time = datetime.fromisoformat(row["time"])
        if time in index:
            raise ValueError(f"Duplicate time {row['time']} in {path}")
        index[time] = row
    return index


def main():
    level = read_rows(LEVEL)
    volume = by_time(read_rows(VOLUME), VOLUME)
    pairs = [(row, volume.get(datetime.fromisoformat(row["time"]))) for row in level]
    unmatched = sum(match is None for _, match in pairs)

    time_columns = ["level_time", "volume_time"] if unmatched else ["time"]
    columns = time_columns + ["level_value", "level_unit", "volume_value", "volume_unit"]

    with OUTPUT.open("w", newline="") as f:
        writer = csv.DictWriter(f, columns, lineterminator="\n")
        writer.writeheader()
        for row, match in pairs:
            out = {
                "level_value": row["value"],
                "level_unit": row["unit_of_measure"],
                "volume_value": match["value"] if match else "",
                "volume_unit": match["unit_of_measure"] if match else "",
            }
            if unmatched:
                out["level_time"] = row["time"]
                out["volume_time"] = match["time"] if match else ""
            else:
                out["time"] = row["time"]
            writer.writerow(out)

    print(f"Level rows:       {len(level)}")
    print(f"Matched volume:   {len(level) - unmatched}")
    print(f"Without a match:  {unmatched}")
    print(f"Output: {OUTPUT}")


if __name__ == "__main__":
    main()
