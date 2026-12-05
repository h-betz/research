#!/usr/bin/env python3
"""Find "rising" days in the Rancocas Creek gage height series.

A day is rising when either:
  1. its last reading is higher than its first reading, or
  2. the water level is rising for a total of 12 hours or more during the day.

Because readings are rounded to 0.01 ft, a slow rise looks like a staircase.
A "rising stretch" therefore runs from the reading before an increase to the
last increase that happens before the next drop. Flat steps between two
increases count as rising; flat water before a drop, or at either end of the
day, does not. Rule 2 adds up all of a day's rising stretches.

Days are calendar days in US Eastern time. The output holds every reading from
each rising day and from the day after it. The source file is only read.
"""

import csv
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"
SOURCE = DATA_DIR / "level" / "primary-time-series-2015-2022.csv"
OUTPUT = DATA_DIR / "level" / "rising-days.csv"

LOCAL_TZ = ZoneInfo("America/New_York")
MIN_RISING_TIME = timedelta(hours=12)


def read_days(path):
    """Return (column names, {local date: [(time, value, row), ...]})."""
    days = defaultdict(list)
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            time = datetime.fromisoformat(row["time"])
            local_date = time.astimezone(LOCAL_TZ).date()
            days[local_date].append((time, float(row["value"]), row))
        columns = reader.fieldnames
    for readings in days.values():
        readings.sort(key=lambda reading: reading[0])
    return columns, days


def rising_time(readings):
    """Total duration of the rising stretches within one day's readings."""
    total = timedelta()
    start = end = None  # bounds of the current rising stretch
    for (t0, v0, _), (t1, v1, _) in zip(readings, readings[1:]):
        if v1 > v0:
            if start is None:
                start = t0
            end = t1
        elif v1 < v0 and start is not None:
            total += end - start
            start = None
    if start is not None:
        total += end - start
    return total


def rising_reasons(readings):
    """Names of the rules this day satisfies (empty if it is not rising)."""
    reasons = []
    if readings[-1][1] > readings[0][1]:
        reasons.append("ended_higher")
    if rising_time(readings) >= MIN_RISING_TIME:
        reasons.append("rose_12h")
    return reasons


def main():
    columns, days = read_days(SOURCE)
    rising = {}
    for date, readings in days.items():
        reasons = rising_reasons(readings)
        if reasons:
            rising[date] = reasons

    days_after = {date + timedelta(days=1) for date in rising}
    selected = sorted(date for date in days if date in rising or date in days_after)

    extra = ["local_date", "is_rising_day", "is_day_after_rising", "rising_reason"]
    row_count = 0
    with OUTPUT.open("w", newline="") as f:
        writer = csv.DictWriter(f, columns + extra, lineterminator="\n")
        writer.writeheader()
        for date in selected:
            for _, _, row in days[date]:
                writer.writerow({
                    **row,
                    "local_date": date.isoformat(),
                    "is_rising_day": date in rising,
                    "is_day_after_rising": date in days_after,
                    "rising_reason": "+".join(rising.get(date, [])),
                })
                row_count += 1

    higher = sum("ended_higher" in r for r in rising.values())
    long_rise = sum("rose_12h" in r for r in rising.values())
    only_long = sum(r == ["rose_12h"] for r in rising.values())
    print(f"Days in dataset:           {len(days)}")
    print(f"Rising days:               {len(rising)}")
    print(f"  ended higher:            {higher}")
    print(f"  rose 12h or more:        {long_rise} ({only_long} did not end higher)")
    print(f"Days written (incl. next): {len(selected)}")
    print(f"Rows written:              {row_count}")
    print(f"Output: {OUTPUT}")


if __name__ == "__main__":
    main()
