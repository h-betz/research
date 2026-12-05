#!/usr/bin/env python3
"""Pair each rising day's rise and flow with the next day's average flow.

Each output row is one rising day ("today") and the day after it (the target
date). The flow columns are blank if a date has no volume readings.

Input is the output of join_rising_days_volume.py. Days are calendar days in
US Eastern time, matching find_rising_days.py.

Average rise: total rise divided by total time spent rising, in ft/hr. A rising
stretch runs from the reading before an increase to the last increase that
happens before the next drop, so flat steps between increases count as rising
time (the same definition find_rising_days.py uses). A day that never rises
gets 0.

Average flow rate: the mean of all the day's volume readings.

Rising days are the ones flagged in rising-days.csv.
"""

import csv
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import fmean
from zoneinfo import ZoneInfo

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"
SOURCE = PROCESSED / "rising-days-level-volume.csv"
RISING = PROCESSED / "level" / "rising-days.csv"
OUTPUT = PROCESSED / "daily-rise-and-flow.csv"

LOCAL_TZ = ZoneInfo("America/New_York")


def read_days(path):
    """Return {local date: [(time, level, volume or None), ...]}."""
    days = defaultdict(list)
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            time = datetime.fromisoformat(row.get("time") or row["level_time"])
            volume = float(row["volume_value"]) if row["volume_value"] else None
            days[time.astimezone(LOCAL_TZ).date()].append(
                (time, float(row["level_value"]), volume)
            )
    for readings in days.values():
        readings.sort(key=lambda reading: reading[0])
    return days


def read_rising_dates(path):
    """Return the set of dates (YYYY-MM-DD) flagged as rising days."""
    with path.open(newline="") as f:
        return {row["local_date"] for row in csv.DictReader(f) if row["is_rising_day"] == "True"}


def average_rise(readings):
    """Total rise over total rising time for one day's readings, in ft/hr."""
    rise = hours = 0.0
    start = end = None  # (time, level) bounding the current rising stretch
    previous = None
    for time, level, _ in readings:
        if previous:
            if level > previous[1]:
                start = start or previous
                end = (time, level)
            elif level < previous[1] and start:
                rise += end[1] - start[1]
                hours += (end[0] - start[0]).total_seconds() / 3600
                start = None
        previous = (time, level)
    if start:
        rise += end[1] - start[1]
        hours += (end[0] - start[0]).total_seconds() / 3600
    return rise / hours if hours else 0.0


def average_flow(readings):
    """Mean of one day's volume readings, formatted; blank if there are none."""
    volumes = [volume for _, _, volume in readings if volume is not None]
    return f"{fmean(volumes):.2f}" if volumes else ""


def main():
    days = read_days(SOURCE)
    rising = sorted(date.fromisoformat(day) for day in read_rising_dates(RISING))
    missing = 0
    with OUTPUT.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow([
            "rising_date",
            "rising_date_rise_ft_per_hr",
            "rising_date_avg_flow_ft3_per_s",
            "target_date",
            "target_date_avg_flow_ft3_per_s",
        ])
        for today in rising:
            target = today + timedelta(days=1)
            target_flow = average_flow(days.get(target, []))
            missing += not target_flow
            writer.writerow([
                today.isoformat(),
                f"{average_rise(days[today]):.4f}",
                average_flow(days[today]),
                target.isoformat(),
                target_flow,
            ])

    print(f"Rows written:             {len(rising)}")
    print(f"Without next-day flow:    {missing}")
    print(f"Output: {OUTPUT}")


if __name__ == "__main__":
    main()
