#!/usr/bin/env python3
"""Writes a synthetic WHOOP data export (round 26, D238).

    python3 -B tools/whoop_fixture.py OUT.zip [--today YYYY-MM-DD]

Every value is invented. The layout is a real export's: four CSV files, each with WHOOP's own header row as a real
export has it (only the headers were read from one, never a value), one row per cycle, sleep, workout or journal
answer, each with its cycle's own time zone. The tests build their own exports with Export; the command line writes
a small 30-day one dated relative to --today, for a live drop.
"""

import csv
import datetime as dt
import io
import sys
import zipfile

CYCLES = "physiological_cycles.csv"
SLEEPS = "sleeps.csv"
WORKOUTS = "workouts.csv"
JOURNAL = "journal_entries.csv"
CYCLE_START = ["Cycle start time", "Cycle end time", "Cycle timezone"]
SLEEP_COLUMNS = [
    "Sleep onset",
    "Wake onset",
    "Sleep performance %",
    "Respiratory rate (rpm)",
    "Asleep duration (min)",
    "In bed duration (min)",
    "Light sleep duration (min)",
    "Deep (SWS) duration (min)",
    "REM duration (min)",
    "Awake duration (min)",
    "Sleep need (min)",
    "Sleep debt (min)",
    "Sleep efficiency %",
    "Sleep consistency %",
]
HEADERS = {
    CYCLES: CYCLE_START
    + [
        "Recovery score %",
        "Resting heart rate (bpm)",
        "Heart rate variability (ms)",
        "Skin temp (celsius)",
        "Blood oxygen %",
        "Day Strain",
        "Energy burned (cal)",
        "Max HR (bpm)",
        "Average HR (bpm)",
    ]
    + SLEEP_COLUMNS,
    SLEEPS: CYCLE_START + SLEEP_COLUMNS + ["Nap"],
    WORKOUTS: CYCLE_START
    + [
        "Workout start time",
        "Workout end time",
        "Duration (min)",
        "Activity name",
        "Activity Strain",
        "Energy burned (cal)",
        "Max HR (bpm)",
        "Average HR (bpm)",
        "HR Zone 1 %",
        "HR Zone 2 %",
        "HR Zone 3 %",
        "HR Zone 4 %",
        "HR Zone 5 %",
        "GPS enabled",
    ],
    JOURNAL: CYCLE_START + ["Question text", "Answered yes", "Notes"],
}
CDT = dt.timezone(dt.timedelta(hours=-5))


def stamp(when):
    """A time as WHOOP writes it: the cycle's local wall time, to the second."""
    return when.strftime("%Y-%m-%d %H:%M:%S") if when else ""


def zone_text(tz):
    """ "UTC-05:00", as WHOOP names a cycle's zone."""
    offset = tz.utcoffset(None)
    minutes = int(offset.total_seconds() // 60)
    sign = "-" if minutes < 0 else "+"
    return f"UTC{sign}{abs(minutes) // 60:02d}:{abs(minutes) % 60:02d}"


class Export:
    """A WHOOP export built row by row; `zone` writes each row's own time zone as given."""

    def __init__(self):
        self.rows = {name: [] for name in HEADERS}

    def _row(self, name, values):
        row = dict.fromkeys(HEADERS[name], "")
        row.update(values)
        self.rows[name].append(row)

    def _cycle_start(self, start, end, zone):
        return {
            "Cycle start time": stamp(start),
            "Cycle end time": stamp(end),
            "Cycle timezone": zone if isinstance(zone, str) else zone_text(start.tzinfo),
        }

    def cycle(self, onset, wake, rhr=None, hrv=None, asleep=None, end=None, zone=None):
        """One cycle: it starts at sleep onset and ends at the next; its recovery is read in that sleep."""
        values = self._cycle_start(onset, end, zone)
        values.update(
            {
                "Recovery score %": "61",
                "Resting heart rate (bpm)": "" if rhr is None else f"{rhr:g}",
                "Heart rate variability (ms)": "" if hrv is None else f"{hrv:g}",
                "Day Strain": "9.4",
                "Energy burned (cal)": "2210",
                "Sleep onset": stamp(onset),
                "Wake onset": stamp(wake),
                "Asleep duration (min)": "" if asleep is None else f"{asleep:g}",
            }
        )
        self._row(CYCLES, values)

    def sleep(self, onset, wake, asleep, nap=False, zone=None):
        values = self._cycle_start(onset, None, zone)
        values.update(
            {
                "Sleep onset": stamp(onset),
                "Wake onset": stamp(wake),
                "Asleep duration (min)": f"{asleep:g}",
                "In bed duration (min)": f"{asleep + 25:g}",
                "Nap": "true" if nap else "false",
            }
        )
        self._row(SLEEPS, values)

    def workout(self, start, minutes):
        values = self._cycle_start(start, None, None)
        values.update({"Workout start time": stamp(start), "Duration (min)": str(minutes), "Activity name": "Running"})
        self._row(WORKOUTS, values)

    def journal(self, start, question):
        values = self._cycle_start(start, None, None)
        values.update({"Question text": question, "Answered yes": "true"})
        self._row(JOURNAL, values)

    def csv_text(self, name):
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=HEADERS[name], lineterminator="\n")
        writer.writeheader()
        writer.writerows(self.rows[name])
        return out.getvalue()

    def write(self, path, made, folder="", leave_out=()):
        """The zip, every member dated `made` (the phone's time when the export was made)."""
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for name in HEADERS:
                if name in leave_out:
                    continue
                info = zipfile.ZipInfo(folder + name, made.timetuple()[:6])
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, self.csv_text(name))
        return path


def month(today, days=30):
    """A synthetic month ending the day before `today`: a night's sleep and its recovery each day."""
    e = Export()
    for back in range(days, 0, -1):
        day = today - dt.timedelta(days=back)
        onset = dt.datetime.combine(day - dt.timedelta(days=1), dt.time(22, 40), CDT)
        wake = dt.datetime.combine(day, dt.time(6, 50), CDT)
        e.cycle(onset, wake, rhr=56 + back % 4, hrv=48 + back % 7, asleep=430 + back % 30)
        e.sleep(onset, wake, 430 + back % 30)
        if back % 6 == 0:
            e.sleep(wake + dt.timedelta(hours=7), wake + dt.timedelta(hours=7, minutes=25), 22, nap=True)
        e.workout(wake + dt.timedelta(hours=10), 40)
    return e


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    today = dt.date.today()
    if "--today" in argv:
        today = dt.date.fromisoformat(argv[argv.index("--today") + 1])
    made = dt.datetime.combine(today, dt.time(9, 0))
    month(today).write(argv[0], made)
    print(argv[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
