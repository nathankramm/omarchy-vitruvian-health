#!/usr/bin/env python3
"""Writes a synthetic Health Auto Export JSON file, Version 2, Summarize Data off (round 77, D581).

    python3 -B tools/hae_fixture.py OUT.json [--today YYYY-MM-DD] [--zip]

Every value and every name is invented. The layout is the one HealthyApps publishes (help.healthyapps.dev: JSON Export
Format, Health Metrics, Workouts): a `data` object of arrays, each metric with its `name`, `units` and `data`, each
reading with its `date` as "yyyy-MM-dd HH:mm:ss Z", its `qty` and its `source`. The tests build their own files with
Export, which also writes the same readings as Apple Health's own export.xml records (`apple_lines`), so one reading
reaches Vitruvian both ways; the command line writes a small 30-day file dated relative to --today, for a live drop.
"""

import datetime as dt
import json
import sys
import zipfile

HK = "HKQuantityTypeIdentifier"
# each metric's name in the app's JSON, its unit there, and the same reading in Apple Health's export: its type and
# its unit as Apple spells it
APPLE = {
    "weight_body_mass": (HK + "BodyMass", None),
    "waist_circumference": (HK + "WaistCircumference", None),
    "vo2_max": (HK + "VO2Max", "mL/min·kg"),
    "height": (HK + "Height", None),
    "resting_heart_rate": (HK + "RestingHeartRate", "count/min"),
    "heart_rate_variability": (HK + "HeartRateVariabilitySDNN", "ms"),
    "step_count": (HK + "StepCount", "count"),
}
SLEEP_VALUES = {
    "Core": "AsleepCore",
    "Deep": "AsleepDeep",
    "REM": "AsleepREM",
    "Asleep": "Asleep",
    "Unspecified": "AsleepUnspecified",
    "In Bed": "InBed",
    "Awake": "Awake",
}
DEFAULT_UNITS = {
    "weight_body_mass": "lb",
    "waist_circumference": "in",
    "vo2_max": "ml/(kg·min)",
    "height": "in",
    "resting_heart_rate": "count/min",
    "heart_rate_variability": "ms",
    "step_count": "count",
    "blood_pressure": "mmHg",
    "sleep_analysis": "hr",
}


def stamp(when):
    """ "yyyy-MM-dd HH:mm:ss Z", as the app writes every reading's time."""
    return when.strftime("%Y-%m-%d %H:%M:%S %z")


class Export:
    """One file's metrics, in the order they were added, and any other array the app writes."""

    def __init__(self):
        self.metrics = {}
        self.order = []
        self.others = {}
        self.workouts = []
        self.top = {}

    def _metric(self, name, units=None):
        if name not in self.metrics:
            self.metrics[name] = {"name": name, "units": units or DEFAULT_UNITS.get(name, ""), "data": []}
            self.order.append(name)
        return self.metrics[name]["data"]

    def reading(self, name, when, qty, source="Test iPhone", units=None, **more):
        self._metric(name, units).append({"qty": qty, "date": stamp(when), "source": source, **more})
        return self

    def pressure(self, when, systolic, diastolic, source="Test Cuff"):
        at = stamp(when)
        point = {"date": at, "start": at, "end": at, "systolic": systolic, "diastolic": diastolic, "source": source}
        self._metric("blood_pressure").append(point)
        return self

    def sleep(self, start, end, value, source="Test Apple Watch"):
        hours = round((end - start).total_seconds() / 3600, 4)
        a, b = stamp(start), stamp(end)
        point = {"date": a, "start": a, "end": b, "startDate": a, "endDate": b, "qty": hours, "value": value}
        self._metric("sleep_analysis").append({**point, "source": source})
        return self

    def sleep_summary(self, day, total, start, end, source="Test Apple Watch"):
        """A day's summary, as Summarize Data on writes it."""
        point = {
            "date": stamp(dt.datetime.combine(day, dt.time(0, 0), start.tzinfo)),
            "totalSleep": total,
            "asleep": 0,
            "core": total,
            "deep": 0,
            "rem": 0,
            "sleepStart": stamp(start),
            "sleepEnd": stamp(end),
            "inBed": total,
            "inBedStart": stamp(start),
            "inBedEnd": stamp(end),
            "awake": 0,
            "source": source,
        }
        self._metric("sleep_analysis").append(point)
        return self

    def raw(self, name, units, points):
        """A metric written as given: one Vitruvian doesn't read, or one in a shape of the test's own."""
        self._metric(name, units).extend(points)
        return self

    def array(self, key, items):
        """Another of the app's arrays (stateOfMind, medications, symptoms, …), written as given."""
        self.others.setdefault(key, []).extend(items)
        return self

    def workout(self, **fields):
        self.workouts.append(fields)
        return self

    def as_dict(self):
        data = {}
        if self.order:
            data["metrics"] = [self.metrics[name] for name in self.order]
        if self.workouts:
            data["workouts"] = self.workouts
        data.update(self.others)
        return {"data": data, **self.top}

    def text(self, indent=None):
        return json.dumps(self.as_dict(), indent=indent, ensure_ascii=False)

    def write(self, path, made=None, zipped=False, member="HealthAutoExport.json", indent=None, extra=()):
        """The file at `path`; zipped, the JSON as `member` with any `extra` (name, bytes) beside it."""
        body = self.text(indent).encode("utf-8")
        if not zipped:
            with open(path, "wb") as f:
                f.write(body)
            return path
        when = (made or dt.datetime(2026, 10, 30, 9, 0)).timetuple()[:6]
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(zipfile.ZipInfo(member, date_time=when), body, zipfile.ZIP_DEFLATED)
            for name, content in extra:
                z.writestr(zipfile.ZipInfo(name, date_time=when), content, zipfile.ZIP_DEFLATED)
        return path

    def apple_lines(self):
        """The same readings as Apple Health's export.xml records (tests/test_apple_health.py's layout)."""
        lines = []
        for name in self.order:
            metric = self.metrics[name]
            for point in metric["data"]:
                lines += _apple(name, metric["units"], point)
        return lines


def _record(kind, value, start, end, unit, source):
    u = f' unit="{unit}"' if unit else ""
    return (
        f'<Record type="{kind}" sourceName="{source}" sourceVersion="17"{u} '
        f'creationDate="{start}" startDate="{start}" endDate="{end}" value="{value}"/>'
    )


def _apple(name, units, point):
    if name == "blood_pressure":
        at, source = point["date"], point["source"]
        return [
            _record(HK + "BloodPressureSystolic", point["systolic"], at, at, "mmHg", source),
            _record(HK + "BloodPressureDiastolic", point["diastolic"], at, at, "mmHg", source),
        ]
    if name == "sleep_analysis":
        kind = "HKCategoryValueSleepAnalysis" + SLEEP_VALUES[point["value"]]
        return [
            f'<Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="{point["source"]}" '
            f'startDate="{point["startDate"]}" endDate="{point["endDate"]}" value="{kind}"/>'
        ]
    kind, unit = APPLE[name]
    return [_record(kind, point["qty"], point["date"], point["date"], unit or units, point["source"])]


def month(today, tz=None):
    """Thirty days before `today`: a weigh-in a week, a resting heart rate, an HRV, steps and a night each day, a
    blood pressure twice a week, a waist at the start, a VO2 max. Each time in `tz`, or as the app writes it: in the
    computer's own zone on that day, so a night reads in the zone it was slept in."""

    def local(day, time):
        naive = dt.datetime.combine(day, time)
        return naive.replace(tzinfo=tz) if tz else naive.astimezone()

    e = Export()
    for back in range(30, 0, -1):
        day = today - dt.timedelta(days=back)
        at = local(day, dt.time(7, 12, 31))
        if back % 7 == 2:
            e.reading("weight_body_mass", at, round(201.4 - (30 - back) * 0.08, 1), source="Test Scale")
        watch = "Test Apple Watch"
        e.reading("resting_heart_rate", at + dt.timedelta(hours=8, seconds=17), 58 + back % 4, source=watch)
        e.reading("heart_rate_variability", at + dt.timedelta(hours=1, seconds=3), 41 + back % 6, source=watch)
        e.reading("step_count", at + dt.timedelta(hours=3, minutes=11), 6100 + 37 * back, source="Test iPhone")
        onset = local(day - dt.timedelta(days=1), dt.time(23, 4, 10))
        e.sleep(onset, onset + dt.timedelta(hours=3, minutes=10), "Core")
        e.sleep(onset + dt.timedelta(hours=3, minutes=10), onset + dt.timedelta(hours=4, minutes=20), "Deep")
        e.sleep(onset + dt.timedelta(hours=4, minutes=20), onset + dt.timedelta(hours=7, minutes=2), "REM")
        if back % 4 == 1:
            e.pressure(at + dt.timedelta(minutes=3), 118 + back % 5, 76 + back % 3)
    e.reading("waist_circumference", local(today - dt.timedelta(days=29), dt.time(7, 30, 4)), 37.4)
    e.reading("vo2_max", local(today - dt.timedelta(days=10), dt.time(18, 4, 51)), 41.3, source="Test Apple Watch")
    return e


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    today = dt.date.today()
    if "--today" in argv:
        today = dt.date.fromisoformat(argv[argv.index("--today") + 1])
    e = month(today)
    e.write(argv[0], dt.datetime.combine(today, dt.time(9)), zipped="--zip" in argv, indent=2)
    print(argv[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
