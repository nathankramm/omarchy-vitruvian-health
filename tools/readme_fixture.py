#!/usr/bin/env python3
"""Writes the README's sample (round 46, 46b): the record behind the README's screenshots and its demo, synthetic only.

    python3 -B tools/readme_fixture.py OUT [--today YYYY-MM-DD]

Every value is invented: a 5'11" man of 40, twelve weeks into a cut, training at home. He weighs in most mornings,
took his tape check-in two days ago and his fitness tests three weeks ago; a DEXA scan and a lab report (every value
inside its printed range) were added as documents. His iPhone and Apple Watch by day (steps, VO2 max, resting heart
rate, HRV as SDNN, and a blood-pressure cuff) went through the real import-apple-health verb two weeks ago and this
morning, and the WHOOP he wears to bed (resting heart rate, HRV as RMSSD, sleep) through the real import-whoop verb
two weeks ago and yesterday, so Records lists both sources' runs. His weight is down under 5% in six months, and his
4-day plan (upper body, lower body, full body, rowing), written from plan-brief and passing plan-check, is accepted
after his last value: Body and Plan show no doctor line and no line asking for a rewrite. His one limit, the left
shoulder, keeps the read-it-yourself line on Plan. Round 46b's blind judge picked him over two other people.

It sits beside tools/sample_fixture.py, whose sample the tests and sample mode read, and borrows its parts; nothing
here changes that sample. Dates are relative to --today (default: VITRUVIAN_TODAY, else today). The folder holds
SAMPLE, so the window shows the SAMPLE DATA badge.
"""

import datetime as dt
import json
import os
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sample_fixture as sample  # noqa: E402  (a sibling tool: -I leaves its folder off the path)
import whoop_fixture  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = 71 * 2.54
BIRTH_YEAR = 1986
LB = sample.LB
ZONE = sample.ZONE
lift, hold, cardio = sample.lift, sample.hold, sample.cardio
# you ÷ ideal per site now: the cut is taking the waist, hips and neck down; the shoulders, chest and arms are behind
SHARE = {
    "neck": 1.04,
    "shoulders": 0.95,
    "chest": 0.98,
    "hips": 1.06,
    "biceps_flexed": 0.94,
    "forearm_flexed": 0.97,
    "wrist": 1.0,
    "thigh_upper": 1.04,
    "thigh_above_knee": 1.0,
    "calf": 0.98,
    "ankle": 1.0,
    "arm_span": 1.0,
}
# how much larger each site was at the first of the six check-ins
DRIFT = {"neck": 0.02, "chest": 0.015, "hips": 0.035, "thigh_upper": 0.03}
TAPE_DAYS = (72, 58, 44, 30, 16, 2)
WAIST_IN = (38.3, 37.8, 37.4, 36.9, 36.5, 36.1)
# a weigh-in most mornings, down a steady 0.35% a week from 205.4 lb, with a morning's own swing
START_LB = 205.4
WEEKLY = 0.0035
SWING_LB = (0.0, 0.4, -0.2, 0.3, -0.4, 0.1, -0.3)
SKIPPED = {80, 73, 61, 52, 47, 33, 26, 19, 12}
FITNESS_AGO = 21
DEXA_AGO = 9
LAB_AGO = 19
LABS = (
    ("total_cholesterol", "CHOLESTEROL, TOTAL", 176, "mg/dL", "100-199"),
    ("ldl_c", "LDL CHOL CALC (NIH)", 94, "mg/dL", "0-99"),
    ("hdl_c", "HDL CHOLESTEROL", 52, "mg/dL", ">39"),
    ("triglycerides", "TRIGLYCERIDES", 88, "mg/dL", "0-149"),
    ("apob", "APOLIPOPROTEIN B", 79, "mg/dL", "<90"),
    ("glucose_fasting", "GLUCOSE", 88, "mg/dL", "70-99"),
    ("hba1c", "HEMOGLOBIN A1C", 5.2, "%", "4.8-5.6"),
)
PROFILE = {
    "where": {"kind": "home", "place": "Austin, TX"},
    "equipment": {
        "barbell_rack": True,
        "bench_flat": True,
        "dumbbells": {"weights": "5–50"},
        "pullup_bar": True,
        "bands": True,
        "rower": True,
    },
    "days_per_week": 4,
    "minutes_per_session": 60,
    "limits": "Left shoulder hurts pressing overhead.",
    "experience": {"level": "3+"},
}
# the Apple Health exports, each imported as it was made, before that morning's weigh-in: two weeks ago and this
# morning, each holding the 30 days before it (the second overlaps the first, as a person's exports do)
EXPORTS_AGO = (14, 0)
EXPORT_AT = (6, 50)
IMPORT_AT = (6, 55)
# the WHOOP exports: each asked for in the morning, emailed within the hour and imported at once, two weeks ago and
# yesterday; each holds the 30 nights up to that morning's wake
WHOOPS_AGO = (15, 1)
WHOOP_MADE_AT = (8, 40)
WHOOP_IMPORT_AT = (9, 10)
WATCH = "Apple Watch"
CUFF = "Blood pressure monitor"

# ---- the plan he was given -----------------------------------------------------------------------------------------

# each press and pull with the cue a coach gives a sore shoulder, and nothing overhead
BENCH_CUE = "elbows tucked, bar to the lower chest: spares the left shoulder"
FLOOR_PRESS_CUE = "palms facing, elbows tucked: spares the left shoulder"
ROW_CUE = "elbow close to your side: spares the left shoulder"
INVERTED_ROW_CUE = "elbows close to your sides, chest to the bar: spares the left shoulder"
# and every other exercise its one cue, how to do it well (round 76): the shoulder's lines already say theirs
CUES = {
    "db_curl": "elbows still at your sides; lower the weight slowly",
    "barbell_back_squat": "brace, then sit down between your heels, chest up",
    "barbell_rdl": "hips back, bar close to your legs, back flat",
    "db_split_squat": "torso tall, front heel down, lower straight down",
    "db_calf_raise": "pause at the top, then lower slowly",
    "barbell_deadlift": "brace, push the floor away, bar close to your legs",
    "dead_bug": "lower back pressed to the floor, move slowly",
    "rower_steady": "legs, then body, then arms; reverse it on the way back",
    "rower_intervals": "drive with the legs on each hard piece",
}
SESSIONS = [
    {
        "name": "Day 1: upper body",
        "exercises": [
            lift("barbell_bench_press", "Bench press", 4, [6, 8], 120, 2, BENCH_CUE),
            lift("db_one_arm_row", "One-arm dumbbell row", 4, [8, 10], 90, 2, ROW_CUE),
            lift("db_lateral_raise", "Dumbbell lateral raise", 3, 12, 60, 2, "raise only to shoulder height"),
            lift("db_curl", "Dumbbell curl", 3, [10, 12], 60, 2, cue=CUES["db_curl"]),
        ],
    },
    {
        "name": "Day 2: lower body",
        "exercises": [
            lift("barbell_back_squat", "Back squat", 4, [5, 8], 150, 2, cue=CUES["barbell_back_squat"]),
            lift("barbell_rdl", "Romanian deadlift", 3, 8, 120, 2, cue=CUES["barbell_rdl"]),
            lift("db_split_squat", "Dumbbell split squat", 3, 10, 90, 2, cue=CUES["db_split_squat"]),
            lift("db_calf_raise", "Dumbbell calf raise", 3, 15, 60, 2, cue=CUES["db_calf_raise"]),
            hold("plank", "Plank", 3, 30, 60, 10, "on the forearms, elbows under the shoulders"),
        ],
    },
    {
        "name": "Day 3: full body",
        "exercises": [
            lift("barbell_deadlift", "Deadlift", 3, 5, 150, 2, cue=CUES["barbell_deadlift"]),
            lift("inverted_row", "Inverted row", 4, [8, 10], 90, 2, INVERTED_ROW_CUE),
            lift("db_floor_press", "Dumbbell floor press", 3, [8, 10], 90, 2, FLOOR_PRESS_CUE),
            lift("dead_bug", "Dead bug", 3, 10, 45, 3, cue=CUES["dead_bug"]),
        ],
    },
    {
        "name": "Day 4: rowing",
        "exercises": [
            cardio("rower_steady", "Easy row", 30, "easy", cue=CUES["rower_steady"]),
            cardio(
                "rower_intervals", "Row intervals", 15, "intervals", cue=CUES["rower_intervals"], hard_s=60, easy_s=90
            ),
        ],
    },
]
# what changes next time, one line per kind the plan holds (D190), whole on its last line at the README's sizes
PROGRESSION = {
    "lifts": "All sets at top reps: add 5 lb or the next dumbbell; at 50 lb, add a rep, then slow the lowering to 3 s. "
    "Any set or hold short: repeat it; short twice in a row: go back one step.",
    "bodyweight": "Top reps on every set with reps to spare: add 1 rep a set.",
    "holds": "Every hold ends with more than 10 s left: add 5 s.",
    "cardio": "A row stays at full sentences: add 2 min, up to the session's 60 min. "
    "The intervals feel steady: add 1 round.",
}
HABITS = ["Spend the 5-minute warm-up on easy rowing and band pull-aparts."]
FOCUS = ["waist", "shoulders", "chest"]
SUMMARY = (
    ". The work is to lose fat while keeping and building muscle: lift three days, row on the fourth and keep protein "
    "high. Build your shoulders and chest without pressing overhead; your hips and neck come down as you lose fat."
)


# ---- the record ----------------------------------------------------------------------------------------------------


def body(w):
    w.add("height", H, 90, "onboarding", "cm", orig={"value": "71", "unit": "in"})
    for ago in range(84, -1, -1):
        if ago in SKIPPED:
            continue
        lb = START_LB * (1 - WEEKLY) ** ((84 - ago) / 7) + SWING_LB[ago % 7]
        w.add("weight", lb * LB, ago, "quick", "kg", recorded=w.at(ago, 7, 30))
    for ago, waist_in in zip(TAPE_DAYS, WAIST_IN, strict=True):
        stamp = w.at(ago, 7, 40)
        w.add(
            "waist",
            waist_in * 2.54,
            ago,
            "checkin",
            "cm",
            recorded=stamp,
            orig={"value": f"{waist_in:g}", "unit": "in"},
        )
        for site, ratio in sample.RATIOS.items():
            now = ratio * H * SHARE[site]
            grown = 1 + DRIFT.get(site, 0.0) * (ago - TAPE_DAYS[-1]) / (TAPE_DAYS[0] - TAPE_DAYS[-1])
            w.add(site, now * grown, ago, "checkin", "cm", recorded=stamp)
    stamp = w.at(FITNESS_AGO, 18, 10)
    w.add("pushups", 34, FITNESS_AGO, "checkin", "count", recorded=stamp)
    w.add("one_leg_stand", 10, FITNESS_AGO, "checkin", "s", recorded=stamp)
    w.add("sit_to_stand", 13, FITNESS_AGO, "checkin", "count", recorded=stamp)


def documents(w):
    w.add(
        "body_fat_pct",
        22.8,
        DEXA_AGO,
        "document",
        "%",
        recorded=w.at(DEXA_AGO, 16, 20),
        doc={"sha256": "0" * 64, "name": "dexa-scan.pdf"},
        approved_via="window",
        proposal=sample.proposal_id(0),
        orig={"value": "22.8", "unit": "%", "label": "Total body fat"},
    )
    doc = {"sha256": "1" * 64, "name": "lab-report.pdf"}
    for metric, label, value, unit, rng in LABS:
        w.add(
            metric,
            value,
            LAB_AGO,
            "document",
            unit,
            recorded=w.at(LAB_AGO - 2, 12, 5),
            doc=doc,
            lab_range=rng,
            approved_via="window",
            proposal=sample.proposal_id(1),
            orig={"value": f"{value:g}", "unit": unit, "label": label},
        )


# ---- Apple Health: the iPhone and the watch by day, and the cuff ---------------------------------------------------


def _apple(when):
    return when.strftime("%Y-%m-%d %H:%M:%S %z")


def _record(kind, value, start, end=None, unit="", source=WATCH):
    u = f' unit="{unit}"' if unit else ""
    device = ' device="&lt;&lt;HKDevice: name:Apple Watch, model:Watch&gt;&gt;"' if source == WATCH else ""
    return (
        f'<Record type="HKQuantityTypeIdentifier{kind}" sourceName="{source}" sourceVersion="26.1"{u}{device} '
        f'creationDate="{_apple(end or start)}" startDate="{_apple(start)}" endDate="{_apple(end or start)}" '
        f'value="{value}"/>'
    )


def apple_export(path, today, export_ago):
    """export.zip as an iPhone writes one: the 30 days of watch, phone and cuff readings before the morning it was
    made. No sleep: the watch charges overnight, and the WHOOP is worn to bed."""
    lines = []
    for ago in range(export_ago + 30, export_ago, -1):
        day = today - dt.timedelta(days=ago)
        at = dt.datetime.combine(day, dt.time(0, 0), ZONE)
        lines.append(_record("RestingHeartRate", 56 + (ago * 5) % 5, at + dt.timedelta(hours=23), unit="count/min"))
        for n, hour in enumerate((9, 13, 19)):
            ms = 44 + (ago * 3 + n * 5) % 12
            lines.append(_record("HeartRateVariabilitySDNN", ms, at + dt.timedelta(hours=hour), unit="ms"))
        for hour, steps in ((8, 2100), (12, 2650), (17, 3100), (20, 1500)):
            count = steps + ((ago * 37 + hour * 11) % 9) * 90
            start = at + dt.timedelta(hours=hour)
            lines.append(
                _record("StepCount", count, start, start + dt.timedelta(minutes=50), unit="count", source="iPhone")
            )
        cuff = at + dt.timedelta(hours=7, minutes=10)
        lines.append(_record("BloodPressureSystolic", 113 + (ago * 3) % 6, cuff, unit="mmHg", source=CUFF))
        lines.append(_record("BloodPressureDiastolic", 72 + (ago * 5) % 5, cuff, unit="mmHg", source=CUFF))
        if ago in (28, 14):
            lines.append(_record("VO2Max", 43.8 if ago == 28 else 44.6, at + dt.timedelta(hours=18), unit="mL/min·kg"))
    made = today - dt.timedelta(days=export_ago)
    exported = dt.datetime.combine(made, dt.time(*EXPORT_AT), ZONE)
    xml = "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<HealthData locale="en_US">',
            f' <ExportDate value="{_apple(exported)}"/>',
            ' <Me HKCharacteristicTypeIdentifierBiologicalSex="HKBiologicalSexMale"/>',
            *[" " + line for line in lines],
            "</HealthData>",
        ]
    )
    info = zipfile.ZipInfo("apple_health_export/export.xml", date_time=(made.year, made.month, made.day, *EXPORT_AT, 0))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(info, xml + "\n")


# ---- WHOOP: the band worn to bed -----------------------------------------------------------------------------------


def whoop_export(path, today, export_ago):
    """WHOOP's export, its own four files: the 30 nights up to the morning it was asked for, each cycle's recovery
    read in the sleep that starts it, a nap now and then, and a workout on most training days."""
    e = whoop_fixture.Export()
    nights = []
    for ago in range(export_ago + 29, export_ago - 1, -1):
        wake_day = today - dt.timedelta(days=ago)
        onset = dt.datetime.combine(wake_day - dt.timedelta(days=1), dt.time(22, 35 + ago % 20), ZONE)
        wake = dt.datetime.combine(wake_day, dt.time(6, 30 + (ago * 7) % 25), ZONE)
        nights.append((ago, onset, wake))
    for n, (ago, onset, wake) in enumerate(nights):
        end = nights[n + 1][1] if n + 1 < len(nights) else None
        asleep = 440 + (ago * 11) % 34 - 12
        e.cycle(onset, wake, rhr=55 + (ago * 3) % 4, hrv=48 + (ago * 5) % 11, asleep=asleep, end=end)
        e.sleep(onset, wake, asleep)
        if ago % 9 == 4:
            e.sleep(wake + dt.timedelta(hours=7), wake + dt.timedelta(hours=7, minutes=25), 21, nap=True)
        if ago % 7 not in (2, 5, 6):
            e.workout(wake + dt.timedelta(hours=11), 50)
    made = dt.datetime.combine(today - dt.timedelta(days=export_ago), dt.time(*WHOOP_MADE_AT))
    e.write(path, made)


# ---- the imports, through the real verbs ---------------------------------------------------------------------------


def run_import(out, w, verb, path, ago, at):
    """One export through the real verb at the moment it was imported: Records lists each as a run, as any import is."""
    os.chmod(path, 0o600)
    when = w.moment(ago, *at)
    env = {
        "PATH": "/usr/bin",
        "LANG": "C.UTF-8",
        "HOME": os.environ.get("HOME", ""),
        "VITRUVIAN_HOME": out,
        "VITRUVIAN_TODAY": w.today.isoformat(),
        "VITRUVIAN_NOW": when.isoformat(timespec="seconds"),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    cmd = [os.path.join(REPO, "bin", "vitruvian"), "--data", out, verb, path]
    done = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
    result = json.loads(done.stdout or "{}")
    if not result.get("ok") or result.get("held"):
        raise SystemExit(f"readme_fixture: the {verb} run did not go through whole: {done.stdout}{done.stderr}")
    # the import finished that morning: its line under the header is long gone
    stamp = when.timestamp()
    os.utime(os.path.join(out, "status.json"), (stamp, stamp))
    return result


def imports(out, w):
    """Each export imported the morning it was made, in that order: WHOOP and Apple Health two weeks ago, WHOOP
    yesterday, Apple Health this morning."""
    folder = os.path.join(out, "downloads")
    os.makedirs(folder, mode=0o700, exist_ok=True)
    apple = os.path.join(folder, "export.zip")
    whoop = os.path.join(folder, "my_whoop_data.zip")
    results = []
    for ago in sorted({*EXPORTS_AGO, *WHOOPS_AGO}, reverse=True):
        if ago in WHOOPS_AGO:
            whoop_export(whoop, w.today, ago)
            results.append(run_import(out, w, "import-whoop", whoop, ago, WHOOP_IMPORT_AT))
        if ago in EXPORTS_AGO:
            apple_export(apple, w.today, ago)
            results.append(run_import(out, w, "import-apple-health", apple, ago, IMPORT_AT))
    return results


# ---- the plan ------------------------------------------------------------------------------------------------------


def plan_of(b):
    """His plan as the agent writes it from the brief `b`: every number from the brief (D118)."""
    waist = next(s for s in b["sites"] if s["id"] == "waist")
    protein = b["nutrition"]["protein_g_per_day"]
    body = {
        "format": 8,
        "brief_id": b["brief_id"],
        "progression": dict(PROGRESSION),
        "focus": list(FOCUS),
        "sessions": SESSIONS,
        "habits": list(HABITS),
        "food": f"Protein {protein['text']}, {protein['per_meal'][1]['text']}. "
        f"Eat a little under your daily energy use: about {sample.calorie_figure(b)} a day.",
        "summary": f"Your waist is {waist['you']} against an ideal of {waist['ideal']}" + SUMMARY,
    }
    # no days named in his setup: the missed day's line, as plan-check asks (round 71)
    body = sample.missed_day(b, body)
    return {**body, "accounted": sample.accounted_rows(b, body)}


def plan(out, w):
    """Your setup, Your details, plan-brief.json, and the plan written from it, accepted at 09:30 (D118)."""
    sys.path.insert(0, sample.ENGINE)
    from vitruvian import brief, card, details, profile, store
    from vitruvian import plan as plans

    now = w.moment(0, *sample.PLAN_TIME)
    st = store.Store(out)
    clean, errors = profile.clean(PROFILE)
    if errors:
        raise SystemExit(f"readme_fixture: the profile is refused: {errors}")
    profile.save(st, clean, now)
    details.save_year(st, BIRTH_YEAR, now)
    v = card.View(st, {}, "us", w.today, now)
    b = brief.write(v)
    if b["priority"] != "waist":
        raise SystemExit(f"readme_fixture: the brief puts {b['priority']} first, not the waist")
    written = plan_of(b)
    reasons = plans.check(written, b)
    if reasons:
        raise SystemExit(f"readme_fixture: the plan fails plan-check: {reasons}")
    plans.save(st, plans.accept(written, b, w.today, now, brief.gates(v)))


def write(out, today):
    if os.path.realpath(out) == os.path.realpath(sample.REAL_DATA):
        raise SystemExit("readme_fixture: refusing to write the real data folder")
    if os.path.exists(out) and os.listdir(out):
        raise SystemExit(f"readme_fixture: {out} is not empty")
    w = sample.Writer(today, sample.made_at(today))
    os.makedirs(os.path.join(out, "plans"), mode=0o700, exist_ok=True)
    os.chmod(out, 0o700)
    body(w)
    documents(w)
    w.entries.sort(key=lambda e: (e["date"][:10], e["id"]))
    index = os.path.join(out, "index.jsonl")
    with open(index, "w", encoding="utf-8") as f:
        for e in w.entries:
            f.write(json.dumps(e, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    os.chmod(index, 0o600)
    sample.archives(out, w.entries)
    with open(os.path.join(out, "SAMPLE"), "w", encoding="utf-8") as f:
        f.write("Synthetic sample data for the README's screenshots. Not a real person.\n")
    os.chmod(os.path.join(out, "SAMPLE"), 0o600)
    results = imports(out, w)
    plan(out, w)
    return results


def main(argv):
    args = list(argv)
    today = os.environ.get("VITRUVIAN_TODAY") or dt.date.today().isoformat()
    if "--today" in args:
        i = args.index("--today")
        today = args[i + 1]
        args = args[:i] + args[i + 2 :]
    if len(args) != 1 or args[0].startswith("-"):
        print(__doc__)
        return 2
    results = write(os.path.abspath(args[0]), dt.date.fromisoformat(today))
    added = ", then ".join(str(r["added"]) for r in results)
    print(f"wrote {args[0]} for {today}: the imports added {added} values")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
