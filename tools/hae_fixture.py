#!/usr/bin/env python3
"""Writes a synthetic Health Auto Export JSON file, Version 2 (round 77, D581; round 78).

    python3 -B tools/hae_fixture.py OUT.json [--today YYYY-MM-DD] [--zip] [--summary [--version1]]

Every value and every name is invented. The layout is the one HealthyApps publishes (help.healthyapps.dev: JSON Export
Format, Health Metrics, Workouts): a `data` object of arrays, each metric with its `name`, `units` and `data`, each
reading with its `date` as "yyyy-MM-dd HH:mm:ss Z", its `qty` and its `source`. The tests build their own files with
Export, which also writes the same readings as Apple Health's own export.xml records (`apple_lines`), so one reading
reaches Vitruvian both ways; the command line writes a small 30-day file dated relative to --today, for a live drop:
Summarize Data off, or with --summary the shape Quick Export's default (Summary) writes: every metric one figure a day
dated 00:00 in the phone's zone, sleep as a day's summary, heart rate as Min, Avg and Max, workouts Version 2 (the
owner's own file, its field names only, item 102); --version1 writes its workouts as Version 1 does, without an id or
a duration, a file Vitruvian refuses.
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


def midnight(day, tz=None):
    """00:00 on `day`, in `tz` or in the computer's own zone that day."""
    naive = dt.datetime.combine(day, dt.time(0, 0))
    return naive.replace(tzinfo=tz) if tz else naive.astimezone()


def file_name(start, end):
    """The name Health Auto Export gives a manual export: its Date Range's first and last days (item 102)."""
    return f"HealthAutoExport-{start.isoformat()}-{end.isoformat()}.json"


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

    def sleep_summary(self, day, total, start, end, source="Test Apple Watch", stages=None, in_bed=None, **more):
        """A day's summary, as Summarize Data on writes it: `stages` (asleep, core, deep, rem) in hours, all core by
        default; `in_bed` its hours in bed, the time asleep by default."""
        asleep, core, deep, rem = stages if stages is not None else (0, total, 0, 0)
        point = {
            "date": stamp(dt.datetime.combine(day, dt.time(0, 0), start.tzinfo)),
            "totalSleep": total,
            "asleep": asleep,
            "core": core,
            "deep": deep,
            "rem": rem,
            "sleepStart": stamp(start),
            "sleepEnd": stamp(end),
            "inBed": total if in_bed is None else in_bed,
            "inBedStart": stamp(start),
            "inBedEnd": stamp(end),
            "awake": 0,
            "source": source,
            **more,
        }
        if source is None:
            del point["source"]
        self._metric("sleep_analysis").append(point)
        return self

    def day(self, name, day, qty, tz, source="Test iPhone", units=None):
        """A day's figure, as Summarize Data on writes one: dated 00:00 that day in the phone's zone."""
        point = {"qty": qty, "date": stamp(midnight(day, tz))}
        if source is not None:
            point["source"] = source
        self._metric(name, units).append(point)
        return self

    def pressure_day(self, day, systolic, diastolic, tz, source="Test Cuff"):
        """A day's blood pressure, Summarize Data on: the average of its readings (the docs), dated 00:00."""
        at = stamp(midnight(day, tz))
        point = {"date": at, "start": at, "end": at, "systolic": systolic, "diastolic": diastolic, "source": source}
        self._metric("blood_pressure").append(point)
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


# the metrics the owner's default Quick Export held (item 102), each name as the app writes it, beside the ones
# Vitruvian reads: every one but those Vitruvian reads is passed over unread
QUICK_OTHERS = (
    ("active_energy", "kcal", 480.0),
    ("blood_oxygen_saturation", "%", 97.0),
    ("flights_climbed", "count", 9.0),
    ("respiratory_rate", "count/min", 14.6),
    ("basal_energy_burned", "kcal", 1980.0),
    ("walking_running_distance", "mi", 3.1),
    ("walking_speed", "mi/hr", 2.9),
    ("walking_step_length", "in", 27.4),
    ("walking_asymmetry_percentage", "%", 1.2),
    ("walking_double_support_percentage", "%", 27.8),
)


def summary_month(today, tz=None, every=False):
    """Thirty days before `today` as Quick Export's Summary writes them (item 102): steps, resting heart rate, heart
    rate (Min, Avg, Max), the night's sleep summary and the other daily metrics, each a day's figure at 00:00 in the
    phone's zone; `every` adds what the owner's file didn't hold but a Summary can: HRV, weight, blood pressure, VO2
    max. Two Version 2 workouts."""
    e = Export()
    for back in range(30, 0, -1):
        day = today - dt.timedelta(days=back)
        zone = tz or midnight(day).tzinfo
        e.day("step_count", day, 6400 + 53 * back, zone, source="Test iPhone|Test Apple Watch")
        e.day("resting_heart_rate", day, 57 + back % 5, zone, source="Test Apple Watch")
        point = {"date": stamp(midnight(day, zone)), "Min": 51, "Avg": 72, "Max": 141, "source": "Test Apple Watch"}
        e.raw("heart_rate", "count/min", [point])
        for name, units, qty in QUICK_OTHERS:
            e.day(name, day, qty, zone, source="Test iPhone|Test Apple Watch", units=units)
        onset = dt.datetime.combine(day - dt.timedelta(days=1), dt.time(23, 6, 0)).astimezone(zone)
        woke = onset + dt.timedelta(hours=7, minutes=12 + back % 9)
        rem, deep = 1.6 + back % 3 / 10, 0.9
        core = round((woke - onset).total_seconds() / 3600 - rem - deep - 0.3, 3)
        total = round(core + rem + deep, 3)
        e.sleep_summary(day, total, onset, woke, stages=(0, core, deep, rem), in_bed=total + 0.3, awake=0.3)
        if every:
            e.day("heart_rate_variability", day, 40 + back % 6, zone, source="Test Apple Watch", units="ms")
            if back % 7 == 2:
                e.day("weight_body_mass", day, round(201.4 - (30 - back) * 0.08, 1), zone, source="Test Scale")
            if back % 4 == 1:
                e.pressure_day(day, 119 + back % 5, 77 + back % 3, zone)
    if every:
        e.day("vo2_max", today - dt.timedelta(days=10), 41.3, tz or midnight(today).tzinfo, source="Test Apple Watch")
    for back in (12, 5):
        start = dt.datetime.combine(today - dt.timedelta(days=back), dt.time(7, 0)).astimezone(tz)
        e.workout(
            id=f"0000000{back:02d}-0000-4000-8000-000000000000",
            name="Outdoor Walk",
            start=stamp(start),
            end=stamp(start + dt.timedelta(minutes=41)),
            duration=2460,
        )
    return e


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    today = dt.date.today()
    if "--today" in argv:
        today = dt.date.fromisoformat(argv[argv.index("--today") + 1])
    e = summary_month(today, every=True) if "--summary" in argv else month(today)
    if "--version1" in argv:
        # Version 1's workouts, which have no id or duration: the file Vitruvian refuses, naming the version to choose
        e.workouts = [{k: v for k, v in w.items() if k not in ("id", "duration")} for w in e.workouts]
    e.write(argv[0], dt.datetime.combine(today, dt.time(9)), zipped="--zip" in argv, indent=2)
    print(argv[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
