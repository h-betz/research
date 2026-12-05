#!/usr/bin/env python3
"""Pair each rising day's rate of rise with the change in flow the next day.

Input is the output of daily_rise_and_flow.py. The flow delta is the following
date's average flow minus the rising date's average flow, so a positive value
means flow went up. It is blank if either flow is missing.
"""

import csv
from pathlib import Path

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"
SOURCE = PROCESSED / "daily-rise-and-flow.csv"
OUTPUT = PROCESSED / "rise-vs-flow-delta.csv"


def flow_delta(row):
    today = row["rising_date_avg_flow_ft3_per_s"]
    tomorrow = row["target_date_avg_flow_ft3_per_s"]
    if not today or not tomorrow:
        return ""
    return f"{float(tomorrow) - float(today):.2f}"


def main():
    with SOURCE.open(newline="") as f:
        rows = list(csv.DictReader(f))

    deltas = [flow_delta(row) for row in rows]
    with OUTPUT.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["date", "rising_date_rise_ft_per_hr", "next_day_flow_delta_ft3_per_s"])
        for row, delta in zip(rows, deltas):
            writer.writerow([row["rising_date"], row["rising_date_rise_ft_per_hr"], delta])

    values = [float(delta) for delta in deltas if delta]
    print(f"Rows written:     {len(rows)}")
    print(f"Without a delta:  {len(rows) - len(values)}")
    print(f"Flow went up:     {sum(v > 0 for v in values)}")
    print(f"Flow went down:   {sum(v < 0 for v in values)}")
    print(f"Unchanged:        {sum(v == 0 for v in values)}")
    print(f"Output: {OUTPUT}")


if __name__ == "__main__":
    main()
