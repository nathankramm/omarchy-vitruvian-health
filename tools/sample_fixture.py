#!/usr/bin/env python3
"""Writes a synthetic sample-data folder for screenshots (§5.1 sample mode, §13 P4).

    python3 -B tools/sample_fixture.py OUT [--review | --estimate] [--cut | --near] [--days] [--today YYYY-MM-DD]
    python3 -B tools/sample_fixture.py OUT --audit [--years]

Every value is invented: a 6'2" man twelve weeks into a cut with a saved home-gym
setup (town only, D124) and a plan made through plan-brief (D118), six full tape
check-ins, 30 days of Apple Health daily data, a lab report
approved (one value outside its printed range, one the dictionary does not map),
and two fitness tests done, sit-to-stand not yet (D86, D155). Dates are
relative to --today (default: VITRUVIAN_TODAY, else today), so the folder looks
current on the day it is written. Nothing is stamped after the moment the folder
is made (round 23): made on --today itself, a time of day still ahead (its
weigh-in at 08:00, its plan at 09:30, both at -05:00) is stamped that moment
instead. Made for another day, or past those times, the bytes are identical.
--review adds a document read by its agent: three values saved, two waiting on its Records line.
--estimate leaves out the DEXA body fat, so every gap is the tape estimate (D108).
--cut starts him 5 kg heavier, so his weight stays over its ideal and his plan is a cut:
the sample's weight is under its ideal, so his own plan holds it (round 25, D212).
--near makes him close to his ideal: his waist 0.7 in over, 14.4 % body fat, every site at its ideal but his shoulders
and chest, a little under (round 64's shots).
--days trains him Monday to Thursday, his plan's days named by them, as Ask's agent left Your setup after his yes: the
change from 3 days a week waits in the window for Undo or Keep (round 70's shots).
--overflow makes every view taller than the window (D136): every lab and
documents, a full downloads list, a long plan and a long pending review.
--audit writes the maximal audit sample instead (tools/audit_fixture.py): every
surface at its fullest, for benches and audits only.
--years adds three years of history behind the audit sample: daily wearable data and weigh-ins, the tape every two
weeks, labs every six months, the fitness tests every three months and a yearly DEXA scan (round 71: the ask brief's
size is measured on it).
The folder holds SAMPLE, so the window shows the SAMPLE DATA badge.
"""

import datetime as dt
import json
import os
import subprocess
import sys
import zipfile

import synthetic_pdf

LB = 0.45359237
H = 74 * 2.54
RATIOS = {
    "neck": 0.217111,
    "shoulders": 0.660701,
    "chest": 0.563504,
    "hips": 0.550426,
    "biceps_flexed": 0.202763,
    "forearm_flexed": 0.176330,
    "wrist": 0.099145,
    "thigh_upper": 0.340758,
    "thigh_above_knee": 0.226411,
    "calf": 0.219480,
    "ankle": 0.130153,
    "arm_span": 1.039614,
}
# you ÷ ideal per site: some over, some under, a few at ideal
SHARE = {
    "neck": 1.03,
    "shoulders": 0.96,
    "chest": 0.97,
    "hips": 1.05,
    "biceps_flexed": 0.95,
    "forearm_flexed": 0.98,
    "wrist": 1.0,
    "thigh_upper": 1.02,
    "thigh_above_knee": 1.0,
    "calf": 0.97,
    "ankle": 1.0,
    "arm_span": 1.0,
}
# how much larger each site was at the first of the six tape check-ins (the cut shrinks them)
DRIFT = {"neck": 0.02, "chest": 0.01, "hips": 0.03, "thigh_upper": 0.03}
TAPE_DAYS = (70, 56, 42, 28, 14, 1)
DAILY_DAYS = range(1, 31)
REAL_DATA = os.path.join(os.path.expanduser("~"), ".local", "share", "vitruvian")
# the sample's story keeps one offset, so its bytes are the same in any time zone
ZONE = dt.timezone(dt.timedelta(hours=-5))
# when the sample's plan was accepted: after its weigh-in, early enough that a plan made later that day is newer
PLAN_TIME = (9, 30)


def made_at(today):
    """The moment the sample is made, by the engine's own clock (VITRUVIAN_NOW, a pinned day's noon, or now), when
    that moment is on `today`; None for a sample of another day, which has no moment of its own to pass."""
    sys.path.insert(0, ENGINE)
    from vitruvian import clock

    now = clock.now(os.environ)
    return now if now.date() == today else None


class Writer:
    def __init__(self, today, made=None):
        self.today = today
        self.made = made
        self.n = 0
        self.entries = []

    def day(self, ago):
        return (self.today - dt.timedelta(days=ago)).isoformat()

    def moment(self, ago, hour, minute=0):
        """That time of the story's day, or the moment the sample is made when that time is still ahead."""
        when = dt.datetime.combine(self.today - dt.timedelta(days=ago), dt.time(hour, minute), ZONE)
        return self.made if self.made is not None and when > self.made else when

    def at(self, ago, hour, minute=0):
        return self.moment(ago, hour, minute).isoformat(timespec="seconds")

    def add(self, metric, value, ago, source, unit, **more):
        self.n += 1
        e = {
            "id": f"01SAMPLE{self.n:018d}",
            "recorded": self.at(ago, 8),
            "metric": metric,
            "value": round(value, 4) if isinstance(value, (int, float)) else value,
            "unit": unit,
            "date": more.pop("date", self.day(ago)),
            "source": source,
            "doc": None,
            "lab_range": None,
            "supersedes": None,
        }
        e.update(more)
        self.entries.append(e)


def proposal_id(n):
    """A sample document's proposal id (ULID-shaped), so Undo works on the sample (D167)."""
    return f"01SAMPLEPROPOSAL{n:010d}"


def archives(out, entries):
    """proposals/<id>.json for each sample document, as `approve` writes them (D167)."""
    folder = os.path.join(out, "proposals")
    os.makedirs(folder, mode=0o700, exist_ok=True)
    by_id = {}
    for e in entries:
        if e.get("proposal"):
            by_id.setdefault(e["proposal"], []).append(e)
    for pid, mine in by_id.items():
        rows = [
            {
                "row": n,
                "metric": e["metric"],
                "label_as_written": e["orig"]["label"],
                "value_as_written": e["orig"]["value"],
                "unit_as_written": e["orig"]["unit"],
                "date_as_written": e["date"][:10],
                "lab_range_as_written": e["lab_range"],
                "page": 1,
            }
            for n, e in enumerate(mine, 1)
        ]
        proposal = {"format": 1, "request_id": pid, "document": {"sha256": mine[0]["doc"]["sha256"]}, "rows": rows}
        dump(
            os.path.join(folder, f"{pid}.json"),
            {
                "action": "approved",
                "at": mine[0]["recorded"],
                "proposal": proposal,
                "fixes": {},
                "rows": [r["row"] for r in rows],
                "entries": [e["id"] for e in mine],
            },
        )


START_KG = 101.0
CUT_START_KG = 106.0
WAIST_IN = (38.6, 38.1, 37.6, 37.2, 36.7, 36.3)
# --near: a man close to his ideal, his waist 0.7 in over, every site at its ideal but the two his plan builds, a little
# under (round 64's shots); his weight near steady, so no weight loss line
NEAR_START_KG = 95.8
NEAR_WEEKLY_LOSS = 0.002
NEAR_WAIST_IN = (35.6, 35.2, 34.8, 34.4, 34.0, 33.6)
NEAR_SHARE = {"shoulders": 0.985, "chest": 0.985}


def body(w, measured=True, start_kg=START_KG, near=False):
    w.add("height", H, 90, "onboarding", "cm", orig={"value": "74", "unit": "in"})
    for ago in range(84, -1, -1):
        kg = start_kg * (1 - (NEAR_WEEKLY_LOSS if near else 0.009)) ** ((84 - ago) / 7)
        w.add("weight", kg, ago, "quick", "kg")
    for ago, waist_in in zip(TAPE_DAYS, NEAR_WAIST_IN if near else WAIST_IN, strict=True):
        w.add("waist", waist_in * 2.54, ago, "checkin", "cm", orig={"value": f"{waist_in:g}", "unit": "in"})
        for site, ratio in RATIOS.items():
            now = ratio * H * (NEAR_SHARE.get(site, 1.0) if near else SHARE[site])
            drift = 0.0 if near else DRIFT.get(site, 0.0)
            w.add(site, now * (1 + drift * (ago - 1) / 69), ago, "checkin", "cm")
    if measured:
        fat = 14.4 if near else 18.6
        w.add(
            "body_fat_pct",
            fat,
            9,
            "document",
            "%",
            doc={"sha256": "0" * 64, "name": "sample-dexa-scan.pdf"},
            approved_via="window",
            proposal=proposal_id(0),
            orig={"value": f"{fat:g}", "unit": "%", "label": "Total body fat"},
        )


def health(w):
    for ago in DAILY_DAYS:
        w.add("resting_hr", 57 + (ago % 4), ago, "apple_health", "bpm", key=f"resting_hr|{w.day(ago)}|")
        w.add("hrv_sdnn", 46 + (ago % 7), ago, "apple_health", "ms", key=f"hrv_sdnn|{w.day(ago)}|Sample Watch")
        w.add("sleep_total", 410 + (ago % 5) * 9, ago, "apple_health", "min", key=f"sleep_total|{w.day(ago)}")
        w.add("steps", 7200 + (ago % 6) * 650, ago, "apple_health", "count", key=f"steps|{w.day(ago)}")
    for ago in DAILY_DAYS:
        s, d = 120 + (ago % 5) * 2, 76 + (ago % 4)
        stamp = w.at(ago, 7, 30)
        w.add("bp_systolic", s, ago, "apple_health", "mmHg", date=stamp, key=f"bp_systolic|{stamp}|Sample Cuff")
        w.add("bp_diastolic", d, ago, "apple_health", "mmHg", date=stamp, key=f"bp_diastolic|{stamp}|Sample Cuff")
    w.add("vo2max", 44.1, 30, "apple_health", "mL/kg/min", key=f"vo2max|{w.day(30)}|Sample Watch")
    w.add("pushups", 32, 30, "checkin", "count")
    w.add("one_leg_stand", 8, 30, "checkin", "s")
    doc = {"sha256": "1" * 64, "name": "sample-lipid-panel.pdf"}
    lab_day = w.day(16)
    for metric, label, value, unit, rng in (
        ("total_cholesterol", "CHOLESTEROL, TOTAL", 188, "mg/dL", "100-199"),
        ("ldl_c", "LDL CHOL CALC (NIH)", 112, "mg/dL", "0-99"),
        ("hdl_c", "HDL CHOLESTEROL", 51, "mg/dL", ">39"),
        ("triglycerides", "TRIGLYCERIDES", 96, "mg/dL", "0-149"),
        ("apob", "APOLIPOPROTEIN B", 86, "mg/dL", "<90"),
        ("hba1c", "HEMOGLOBIN A1C", 5.3, "%", "4.8-5.6"),
        # a common lab the dictionary maps since D133: it shows under Labs
        ("vitamin_d_25oh", "VITAMIN D, 25-OH", 38, "ng/mL", "30-100"),
    ):
        w.add(
            metric,
            value,
            16,
            "document",
            unit,
            doc=doc,
            lab_range=rng,
            approved_via="window",
            proposal=proposal_id(1),
            orig={"value": f"{value:g}", "unit": unit, "label": label},
            date=lab_day,
        )


ENGINE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "python")

BIRTH_YEAR = 1986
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
    "experience": {"level": "3+", "note": "Enjoys rowing; avoids running."},
}


# a row loads the shoulder too (round 28): the sample's left shoulder needs its workaround
ROW_SPARE = "elbow close to your side: spares the left shoulder"


def lift(ex_id, name, sets, reps, rest_s, rir, workaround="", cue=""):
    """A lift's full dose (D137): sets, reps (or a range), rest in seconds, reps in reserve; its cue only when given
    (round 76), so a plan without one is as before."""
    return {
        "id": ex_id,
        "name": name,
        "sets": sets,
        "reps": reps,
        "rest_s": rest_s,
        "rir": rir,
        "workaround": workaround,
        **({"cue": cue} if cue else {}),
    }


def hold(ex_id, name, sets, seconds, rest_s, left_s, workaround="", cue=""):
    """A timed item's dose (D147): sets, seconds, rest, and left_s seconds in reserve; its cue only when given."""
    return {
        "id": ex_id,
        "name": name,
        "sets": sets,
        "seconds": seconds,
        "rest_s": rest_s,
        "left_s": left_s,
        "workaround": workaround,
        **({"cue": cue} if cue else {}),
    }


def cardio(ex_id, name, minutes, effort, cue="", **intervals):
    """Minutes and effort: the talk test (easy, moderate) or intervals with their times (D137); its cue only when
    given."""
    return {
        "id": ex_id,
        "name": name,
        "minutes": minutes,
        "effort": effort,
        **intervals,
        **({"cue": cue} if cue else {}),
    }


SPARE = "elbows tucked, never overhead: spares the left shoulder"


# what a real plan would say of what it doesn't work on directly (D179), by the brief's own kinds
ACCOUNTED_LINES = {
    "ideal": "These follow as you lose fat and keep training.",
    "gap": "These set how much work there is.",
    "trend": "The plan keeps this direction going.",
    "lab": "Food and cardio lean toward these.",
    "hrv": "Easy days stay easy while this recovers.",
}


def accounted_rows(b, p):
    """One row per kind for each `to_account` id the plan doesn't focus on or state."""
    said = " ".join([p["summary"], p["food"], *p["habits"]])
    kinds = {}
    for row in b["to_account"]:
        if row["id"] not in p["focus"] and not (row["value"] and row["value"] in said):
            kinds.setdefault(row["kind"], []).append(row["id"])
    return [
        {"ids": ids[i : i + 10], "line": ACCOUNTED_LINES[kind]}
        for kind, ids in kinds.items()
        for i in range(0, len(ids), 10)
    ]


def sample_plan(b, days=False):
    """A plan whose every number comes from the brief `b` (D118), under its priority (D125), each
    exercise with its full dose and each session inside the setup's 60 minutes (D137). `days`: on Monday to
    Thursday, each session named by its day, the upper body twice; else Day 1 to 3, with the habit on a missed day."""
    p = plan_body(b)
    if days:
        upper, lower, rowing = p["sessions"]
        named = [("Monday", upper), ("Tuesday", lower), ("Wednesday", rowing), ("Thursday", upper)]
        p["sessions"] = [{**s, "name": day + ":" + s["name"].split(":", 1)[1]} for day, s in named]
    return {**missed_day(b, p), "accounted": accounted_rows(b, p)}


# with no days named in Your setup, the plan says what to do about a missed day (round 71)
MISSED_DAY = "Do the days in order. If you miss one, do it at your next chance and keep going."


def missed_day(b, p):
    """The plan with its habit on a missed day when the brief names no days."""
    return p if b.get("training_days") else {**p, "habits": [*p["habits"], MISSED_DAY]}


# --days (round 70): the days Ask's agent set after his yes, and the setup it changed
WEEKDAYS = ["mon", "tue", "wed", "thu"]
DAYS_BEFORE = {"days_per_week": 3, "weekdays": []}


def setup_change(out, w):
    """setup-change.json as ask-set-days leaves it: 3 days a week before, Monday to Thursday after."""
    dump(
        os.path.join(out, "setup-change.json"),
        {
            "format": 1,
            "request_id": "01SAMPLEASK",
            "at": w.at(0, *PLAN_TIME),
            "before": dict(DAYS_BEFORE),
            "after": {"days_per_week": PROFILE["days_per_week"], "weekdays": list(WEEKDAYS)},
        },
    )


# what changes next time, one line per kind the plan holds (D190): the step's size, what happens at the heaviest
# dumbbell Your setup lists, and once, for every kind, what a short set or a stall changes (D193)
PROGRESSION = {
    "lifts": "All sets at top reps: add 5 lb or the next dumbbell; at 50 lb, add a rep, then slow the lowering to 3 s. "
    "Any set or hold short: repeat it; short two sessions running: go back one step.",
    "bodyweight": "Top reps on every set with reps to spare: add 1 rep a set.",
    "holds": "Every hold ends with more than 10 s left: add 5 s.",
    "cardio": "A row stays at full sentences: add 2 min, up to the session's 60 min. "
    "The intervals feel steady: add 1 round.",
}
# what the days and the food line don't say: the warm-up, the app's rule; no habit as filler (D193)
HABITS = [
    "Spend the 5-minute warm-up on easy rowing and band pull-aparts.",
]


def calorie_figure(b):
    """One daily figure from the intake range, as an agent picks one: its middle, to the nearest 50 kcal."""
    intake = b["nutrition"]["intake_kcal_per_day"]
    return f"{round((intake['low'] + intake['high']) / 100) * 50:,} kcal"


HOLD_FOOD = "Eat about what holds your weight steady."
HOLD_SUMMARY = (
    ", and your weight is under its ideal, so the work is to build muscle at a steady weight: lift on most training "
    "days, keep protein high and row easy on the others. Build your shoulders and chest without pressing overhead."
)
CUT_SUMMARY = (
    ". The work is to lose fat while keeping and building muscle: lift on most training days, keep protein high and "
    "row easy on the others. Build your shoulders and chest without pressing overhead; your hips and neck come down "
    "as you lose fat."
)


def plan_body(b):
    waist = next(s for s in b["sites"] if s["id"] == "waist")
    n = b["nutrition"]
    cut = b["priority"] == "waist"
    return {
        "format": 8,
        "brief_id": b["brief_id"],
        "progression": dict(PROGRESSION),
        # the two the summary names; plan-check confirms both are under ideal. The sample's weight is under its
        # ideal, so his plan holds his weight and builds muscle (round 29); P6's record of 60 days ago is a cut
        "focus": ["waist", "shoulders", "chest"] if cut else ["shoulders", "chest"],
        "sessions": [
            {
                "name": "Day 1: upper body",
                "exercises": [
                    lift("barbell_bench_press", "Bench press", 4, [6, 8], 120, 2, SPARE),
                    lift(
                        "pull_up",
                        "Pull-ups",
                        4,
                        [6, 10],
                        120,
                        2,
                        "palms facing, no dead hang: spares the left shoulder",
                    ),
                    lift("db_lateral_raise", "Dumbbell lateral raise", 3, 12, 60, 2, "raise only to shoulder height"),
                    lift("db_curl", "Dumbbell curl", 3, [10, 12], 60, 2),
                    cardio("rower_steady", "Easy row to finish", 10, "easy"),
                ],
            },
            {
                "name": "Day 2: lower body",
                "exercises": [
                    lift("barbell_back_squat", "Back squat", 4, [5, 8], 150, 2),
                    lift("barbell_rdl", "Romanian deadlift", 3, 8, 120, 2),
                    lift("db_calf_raise", "Dumbbell calf raise", 3, 15, 60, 2),
                    lift("dead_bug", "Dead bug", 3, 10, 45, 3),
                    hold("plank", "Plank", 3, 30, 60, 10, "on the forearms, elbows under the shoulders"),
                ],
            },
            {
                "name": "Day 3: rowing",
                "exercises": [
                    cardio("rower_steady", "Easy row", 30, "easy"),
                    cardio("rower_intervals", "Row intervals", 15, "intervals", hard_s=60, easy_s=90),
                ],
            },
        ],
        "habits": list(HABITS),
        "food": f"Protein {n['protein_g_per_day']['text']}, {n['protein_g_per_day']['per_meal'][1]['text']}. "
        + (f"Eat a little under your daily energy use: about {calorie_figure(b)} a day." if cut else HOLD_FOOD),
        "summary": f"Your waist is {waist['you']} against an ideal of {waist['ideal']}"
        + (CUT_SUMMARY if cut else HOLD_SUMMARY),
    }


# --overflow (D136): (metric, label as written, value, unit, range) for one more lab report
OVERFLOW_LABS = [
    ("glucose_fasting", "GLUCOSE, FASTING", 91, "mg/dL", "65-99"),
    ("tsh", "TSH", 1.9, "uIU/mL", "0.45-4.5"),
    ("ferritin", "FERRITIN", 142, "ng/mL", "30-400"),
    ("testosterone_total", "TESTOSTERONE, TOTAL", 612, "ng/dL", "264-916"),
    ("egfr", "EGFR", 96, "mL/min/1.73m2", ">59"),
    ("alt", "ALT (SGPT)", 22, "IU/L", "0-44"),
    ("hemoglobin", "HEMOGLOBIN", 15.1, "g/dL", "13.0-17.7"),
    ("non_hdl_c", "NON-HDL CHOLESTEROL", 137, "mg/dL", "0-129"),
    ("lpa_molar", "LIPOPROTEIN (A)", 38, "nmol/L", "<75"),
    ("hs_crp", "HS-CRP", 0.8, "mg/L", "0.0-3.0"),
]


def overflow(w):
    """Every lab and a dozen documents (D136): every view outgrows the window."""
    day = 40
    doc = {"sha256": "3" * 64, "name": "sample-annual-panel.pdf"}
    for metric, label, value, unit, rng in OVERFLOW_LABS:
        w.add(
            metric,
            value,
            day,
            "document",
            unit,
            doc=doc,
            lab_range=rng,
            approved_via="window",
            proposal=proposal_id(3),
            orig={"value": f"{value:g}", "unit": unit, "label": label},
        )
    for i in range(10):
        visit = {"sha256": f"{4 + i:x}" * 64, "name": f"sample-visit-{i + 1:02d}.pdf"}
        w.add(
            "bp_systolic",
            118 + i,
            45 + 7 * i,
            "document",
            "mmHg",
            doc=visit,
            approved_via="window",
            proposal=proposal_id(4 + i),
            orig={"value": str(118 + i), "unit": "mmHg", "label": "BP SYSTOLIC"},
        )


def overflow_plan(b):
    """The sample plan with four full sessions, every one inside the setup's 60 minutes: no hold, so no
    Holds line (D190)."""
    p = sample_plan(b)
    p["progression"] = {k: v for k, v in PROGRESSION.items() if k != "holds"}
    p["sessions"] = [
        {
            "name": "Day 1: upper body",
            "exercises": [
                lift("barbell_bench_press", "Bench press", 4, [6, 8], 120, 2, SPARE),
                lift("pull_up", "Pull-ups", 4, [6, 10], 120, 2, "palms facing, no dead hang: spares the left shoulder"),
                lift("db_one_arm_row", "One-arm dumbbell row", 3, [8, 10], 60, 2, ROW_SPARE),
                lift("db_lateral_raise", "Dumbbell lateral raise", 3, 12, 45, 2, "raise only to shoulder height"),
                lift("db_curl", "Dumbbell curl", 3, [10, 12], 45, 2),
                lift("band_pull_apart", "Band pull-apart", 3, 15, 30, 3, "arms below shoulder height"),
                cardio("rower_steady", "Easy row to finish", 5, "easy"),
            ],
        },
        {
            "name": "Day 2: lower body",
            "exercises": [
                lift("barbell_back_squat", "Back squat", 4, [5, 8], 150, 2),
                lift("barbell_rdl", "Romanian deadlift", 3, 8, 120, 2),
                lift("db_split_squat", "Dumbbell split squat", 3, [8, 10], 60, 2),
                lift("db_calf_raise", "Dumbbell calf raise", 3, 15, 45, 2),
                lift("dead_bug", "Dead bug", 3, 10, 30, 3),
                lift("bird_dog", "Bird dog", 3, 10, 30, 3, "reach with the right arm only: spares the left shoulder"),
            ],
        },
        {
            "name": "Day 3: rowing",
            "exercises": [
                cardio("rower_steady", "Easy row", 25, "easy"),
                cardio("rower_intervals", "Row intervals", 15, "intervals", hard_s=60, easy_s=90),
                cardio("rower_steady", "Cool-down row", 5, "easy"),
            ],
        },
        {
            "name": "Day 4: full body",
            "exercises": [
                lift("barbell_deadlift", "Deadlift", 3, 5, 150, 2),
                lift("db_bench_press", "Dumbbell bench press", 3, [8, 10], 90, 2, SPARE),
                lift("inverted_row", "Inverted row", 3, [8, 12], 60, 2, ROW_SPARE),
                lift("db_goblet_squat", "Goblet squat", 3, [10, 12], 60, 2),
                cardio("rower_steady", "Easy row", 10, "easy"),
            ],
        },
    ]
    return p


def plan_through_brief(out, w, long_plan=False, audit=None, days=False):
    """Saves the profile, writes plan-brief.json, and accepts a plan written from it (D118). `audit`: the
    audit module, whose profile and plan are used instead. `days`: on Monday to Thursday (--days)."""
    sys.path.insert(0, ENGINE)
    from vitruvian import brief, card, details, plan, profile, store

    today = w.today
    now = w.moment(0, *PLAN_TIME)
    st = store.Store(out)
    clean, errors = profile.clean(audit.profile() if audit else {**PROFILE, "weekdays": WEEKDAYS} if days else PROFILE)
    if errors:
        raise SystemExit(f"sample_fixture: the sample profile is refused: {errors}")
    profile.save(st, clean, now)
    # Your details (D163): the sample's birth year
    details.save_year(st, BIRTH_YEAR, now)
    v = card.View(st, {}, "us", today, now)
    b = brief.write(v)
    if audit:
        p = missed_day(b, audit.plan_body(b, accounted_rows, calorie_figure))
    else:
        p = overflow_plan(b) if long_plan else sample_plan(b, days)
    reasons = plan.check(p, b)
    if reasons:
        raise SystemExit(f"sample_fixture: the sample plan fails plan-check: {reasons}")
    plan.save(st, plan.accept(p, b, today, now, brief.gates(v)))


def review_files(w):
    today = w.today
    request = {
        "format": 1,
        "kind": "add",
        "request_id": "01SAMPLEREQUEST00000000000",
        "document": {"sha256": "2" * 64, "name": "sample-visit-summary.pdf", "path": ""},
        "started": w.at(0, 9),
    }
    # ISO: a slashed day like 11/09/2026 is valid both ways and waits for its own look (round 25)
    day = (today - dt.timedelta(days=3)).isoformat()
    rows = [
        (1, "glucose_fasting", "GLUCOSE, FASTING", "5.1", "mmol/L", "3.9-5.5"),
        (2, "ldl_c", "LDL-C", "2.9", "mg/dL", "<2.6"),
        (3, "bp_systolic", "Blood pressure (sys)", "122", "mmHg", None),
        (4, "ferritin", "FERRITIN", "142", "ng/mL", "38-380"),
        (5, "hdl_c", "HDL", "51", None, ">39"),
    ]
    proposal = {
        "format": 1,
        "request_id": request["request_id"],
        "document": {"sha256": "2" * 64, "kind": "visit summary"},
        "rows": [
            {
                "row": n,
                "metric": m,
                "label_as_written": label,
                "value_as_written": v,
                "unit_as_written": u,
                "date_as_written": day,
                "lab_range_as_written": r,
                "page": 1,
            }
            for n, m, label, v, u, r in rows
        ],
        "notes": "Sample visit summary, page 1.",
    }
    return request, proposal


def agent_check(out, w):
    """The agent's own proposal-check, as it runs it at the end of its read: the values that pass every check save
    themselves, and only the flagged ones wait on the document's Records line (round 64). The engine runs on this
    folder alone, at the sample's own moment."""
    engine = os.path.join(os.path.dirname(ENGINE), "bin", "vitruvian")
    env = {**os.environ, "VITRUVIAN_HOME": out, "VITRUVIAN_TODAY": w.today.isoformat(), "VITRUVIAN_NOW": w.at(0, 9, 30)}
    subprocess.run([engine, "proposal-check"], env=env, capture_output=True, check=False, timeout=120)
    steady_ids(out)


def steady_ids(out):
    """The engine names each value it saves at random; a committed sample is the same at every run, so the values the
    check saved are named in their order, and the lock file it left goes."""
    path = os.path.join(out, "index.jsonl")
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines(keepends=True)
    n = 0
    for i, line in enumerate(lines):
        e = json.loads(line)
        if e.get("approved_via") == "auto":
            n += 1
            lines[i] = line.replace(f'"id":"{e["id"]}"', f'"id":"01SAMPLEAUTO{n:014d}"', 1)
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)
    lock = os.path.join(out, ".lock")
    if os.path.exists(lock):
        os.remove(lock)


SAMPLE_LAB = """SYNTHETIC SAMPLE DOCUMENT - NOT A REAL PERSON
Example Labs                      Collected: {day}
LIPID PANEL
  CHOLESTEROL, TOTAL    188  mg/dL   100-199
  LDL CHOL CALC (NIH)   112  mg/dL   0-99
  HDL CHOLESTEROL        51  mg/dL   >39
"""
SAMPLE_VISIT = """SYNTHETIC SAMPLE DOCUMENT - NOT A REAL PERSON
Visit summary                      Date: {day}
Blood pressure 122/78 mmHg   Weight 200 lb   Glucose, fasting 5.1 mmol/L
"""


def overflow_review(request, proposal):
    """A long pending review (D136): every overflow lab, at three collection dates, as one more
    document's rows (the 17-lab dictionary, D163, is too short for one date to overflow). Each is marked unsure, so it
    waits on the document's Records line rather than saving itself (round 64)."""
    rows = list(proposal["rows"])
    dates = (rows[0]["date_as_written"], "2026-06-02", "2026-03-03")
    labs = [(lab, date) for date in dates for lab in OVERFLOW_LABS]
    for i, ((metric, label, value, unit, rng), date) in enumerate(labs, start=len(rows) + 1):
        rows.append(
            {
                **rows[0],
                "row": i,
                "metric": metric,
                "label_as_written": label,
                "value_as_written": f"{value:g}",
                "unit_as_written": unit,
                "lab_range_as_written": rng,
                "date_as_written": date,
                "unsure": True,
            }
        )
    return request, {**proposal, "rows": rows}


def downloads(out, today, many=False):
    """The sample's own synthetic downloads/ for the Add a document picker (D66): never ~/Downloads."""
    folder = os.path.join(out, "downloads")
    os.makedirs(folder, mode=0o700, exist_ok=True)
    os.chmod(folder, 0o700)
    files = [
        ("sample-visit-summary.pdf", 1, SAMPLE_VISIT),
        ("sample-lab-report.pdf", 3, SAMPLE_LAB),
    ]
    if many:
        files += [(f"sample-scan-{i:02d}.pdf", 6 + i, SAMPLE_LAB) for i in range(1, 9)]
    # PDFs with a text layer: Add a document lists a health report by its own text (round 65, D512)
    for name, ago, text in files:
        day = today - dt.timedelta(days=ago)
        path = os.path.join(folder, name)
        with open(path, "wb") as f:
            f.write(synthetic_pdf.document(text.format(day=day.strftime("%m/%d/%Y")).splitlines()))
        _stamp(path, day)
    zday = today - dt.timedelta(days=5)
    path = os.path.join(folder, "export.zip")
    info = zipfile.ZipInfo("apple_health_export/export.xml", date_time=(zday.year, zday.month, zday.day, 12, 0, 0))
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<HealthData locale="en_US">\n'
        f' <ExportDate value="{zday.isoformat()} 12:00:00 -0500"/>\n'
        ' <Record type="HKQuantityTypeIdentifierBodyMass" sourceName="Sample Scale" unit="lb" '
        f'startDate="{(zday - dt.timedelta(days=1)).isoformat()} 07:00:00 -0500" '
        f'endDate="{(zday - dt.timedelta(days=1)).isoformat()} 07:00:00 -0500" value="201.2"/>\n'
        "</HealthData>\n"
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(info, xml)
    _stamp(path, zday)


def _stamp(path, day):
    os.chmod(path, 0o600)
    t = dt.datetime.combine(day, dt.time(12, 0)).timestamp()
    os.utime(path, (t, t))


def dump(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    os.chmod(path, 0o600)


def write(out, today, review, estimate=False, many=False, audit=False, cut=False, near=False, days=False, years=False):
    if os.path.realpath(out) == os.path.realpath(REAL_DATA):
        raise SystemExit("sample_fixture: refusing to write the real data folder")
    # the README's Sample data steps run this from an install: a record moved elsewhere is refused too (round 49)
    if os.path.isdir(out) and os.listdir(out) and not os.path.exists(os.path.join(out, "SAMPLE")):
        raise SystemExit(f"sample_fixture: {out} is not empty and is not a sample: name a new folder")
    w = Writer(today, made_at(today))
    if audit or years:
        return write_audit(out, w, years)
    os.makedirs(os.path.join(out, "plans"), mode=0o700, exist_ok=True)
    os.chmod(out, 0o700)
    body(w, measured=not estimate, start_kg=NEAR_START_KG if near else CUT_START_KG if cut else START_KG, near=near)
    health(w)
    if many:
        overflow(w)
    w.entries.sort(key=lambda e: (e["date"][:10], e["id"]))
    with open(os.path.join(out, "index.jsonl"), "w", encoding="utf-8") as f:
        for e in w.entries:
            f.write(json.dumps(e, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    os.chmod(os.path.join(out, "index.jsonl"), 0o600)
    archives(out, w.entries)
    dump(
        os.path.join(out, "status.json"),
        {
            "state": "done",
            "message": "Imported 120 new values",
            "progress": 1,
            "finished": w.at(0, 7),
        },
    )
    downloads(out, today, many)
    with open(os.path.join(out, "SAMPLE"), "w", encoding="utf-8") as f:
        f.write("Synthetic sample data for screenshots. Not a real person.\n")
    os.chmod(os.path.join(out, "SAMPLE"), 0o600)
    plan_through_brief(out, w, long_plan=many, days=days)
    if days:
        setup_change(out, w)
    if review or many:
        request, proposal = review_files(w)
        if many:
            request, proposal = overflow_review(request, proposal)
        dump(os.path.join(out, "request.json"), request)
        dump(os.path.join(out, "proposal.json"), proposal)
        agent_check(out, w)


def write_audit(out, w, years=False):
    """The maximal audit sample: the sample's body and DEXA scan, then every other surface at its fullest; with
    `years`, three years of history behind it."""
    # run with -I, the tool's own folder is not on the path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import audit_fixture as audit

    today = w.today
    os.makedirs(os.path.join(out, "plans"), mode=0o700, exist_ok=True)
    os.chmod(out, 0o700)
    body(w)
    audit.daily(w, DAILY_DAYS)
    audit.fitness(w)
    audit.lab_docs(w, proposal_id)
    audit.visits(w, proposal_id)
    if years:
        audit.years(w, proposal_id, RATIOS, H)
    w.entries.sort(key=lambda e: (e["date"][:10], e["id"]))
    with open(os.path.join(out, "index.jsonl"), "w", encoding="utf-8") as f:
        for e in w.entries:
            f.write(json.dumps(e, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    os.chmod(os.path.join(out, "index.jsonl"), 0o600)
    archives(out, w.entries)
    dump(
        os.path.join(out, "status.json"),
        {
            "state": "done",
            "message": "Imported 1,240 new values",
            "progress": 1,
            "finished": w.at(0, 7),
        },
    )
    downloads(out, today, many=True)
    with open(os.path.join(out, "SAMPLE"), "w", encoding="utf-8") as f:
        f.write("Synthetic sample data for audits. Not a real person.\n")
    os.chmod(os.path.join(out, "SAMPLE"), 0o600)
    plan_through_brief(out, w, audit=audit)
    request, proposal = audit.review_files(w)
    dump(os.path.join(out, "request.json"), request)
    dump(os.path.join(out, "proposal.json"), proposal)
    agent_check(out, w)


def main(argv):
    args = list(argv)
    review = "--review" in args
    estimate = "--estimate" in args
    many = "--overflow" in args
    audit = "--audit" in args
    cut = "--cut" in args
    near = "--near" in args
    days = "--days" in args
    years = "--years" in args
    flags = ("--review", "--estimate", "--overflow", "--audit", "--cut", "--near", "--days", "--years")
    args = [a for a in args if a not in flags]
    today = os.environ.get("VITRUVIAN_TODAY") or dt.date.today().isoformat()
    if "--today" in args:
        i = args.index("--today")
        today = args[i + 1]
        args = args[:i] + args[i + 2 :]
    if len(args) != 1:
        print(__doc__)
        return 2
    write(os.path.abspath(args[0]), dt.date.fromisoformat(today), review, estimate, many, audit, cut, near, days, years)
    extra = " with a pending review" if review else " without measured body fat" if estimate else ""
    extra = " that overflows every view" if many else extra
    extra = ", the maximal audit sample" if audit or years else extra
    extra += " with three years of history" if years else ""
    extra += ", heavier, on a cut" if cut else ""
    extra += ", close to his ideal" if near else ""
    extra += ", Monday to Thursday after Ask's change" if days else ""
    print(f"wrote {args[0]} for {today}{extra}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
