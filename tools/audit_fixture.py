"""The maximal audit sample (round 18): every surface at its fullest, for benches and audits only.

    python3 -B tools/sample_fixture.py OUT --audit

The normal sample stays as it is. This one is a gym with every item a setup can tick and every text box
at its limit, every Body site and every lab filled in (labs out of range and over 12 months old), every
fitness test done (one overdue), a full Review queue (rows held, a large change, many dates), many
documents in Records, and a 6-day plan with the most exercises the setup's minutes allow, the longest
names and notes, and every progression kind at its line limit. Values reach three and four digits.
Every value is invented."""

import datetime as dt
import json
import os

LONG_PLACE = "Kestrel Bay Barbell and Conditioning Club, 1 Harbor Way, Kestrel Bay"
OTHER = (
    "GHD, landmine, reverse hyper, belt squat, sissy squat bench, Nordic bench, safety squat bar, cambered bar, "
    "Swiss bar, log, axle, yoke, farmers handles, prowler, tire, atlas stones, chains, more bands"
)
LIMITS = (
    "Left shoulder aches when pressing overhead and on dips, so no pressing above the head at all; the right "
    "knee clicks on deep squats and lunges, so every squat stops at a box set a little above parallel."
)
NOTE = (
    "Likes the sled, the rower and the ski erg; avoids the treadmill and long runs; trains early before work, "
    "so sessions must end on time; prefers machines late in a session; enjoys carries, long holds."
)


def equipment():
    """Every item a setup can tick, the weights stated where a box takes them (D191)."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(here, "data", "equipment.json"), encoding="utf-8") as f:
        rows = json.load(f)["equipment"]
    stated = {
        "dumbbells": {"weights": "5–150"},
        "kettlebells": {"weights": "18, 26, 35, 44, 53, 62, 70, 88, 106"},
        "other": {"text": OTHER},
    }
    return {r["id"]: stated.get(r["id"], True) for r in rows if not r.get("always")}


def profile():
    """Your setup at its fullest: a gym, every item, every box at its limit, 6 days of 90 minutes."""
    return {
        "where": {"kind": "gym", "place": LONG_PLACE},
        "equipment": equipment(),
        "days_per_week": 6,
        "minutes_per_session": 90,
        "limits": LIMITS,
        "experience": {"level": "1-3", "note": NOTE},
    }


# (metric, label as written, value, unit, range, days ago): every lab, several outside their range, some over
# 12 months old, three and four digits
LABS = [
    ("total_cholesterol", "CHOLESTEROL, TOTAL", 268, "mg/dL", "100-199", 16),
    ("ldl_c", "LDL CHOLESTEROL CALCULATED (MARTIN-HOPKINS)", 181, "mg/dL", "0-99", 16),
    ("hdl_c", "HDL CHOLESTEROL", 34, "mg/dL", ">39", 16),
    ("non_hdl_c", "NON-HDL CHOLESTEROL", 234, "mg/dL", "0-129", 16),
    ("triglycerides", "TRIGLYCERIDES", 1240, "mg/dL", "0-149", 16),
    ("apob", "APOLIPOPROTEIN B", 142, "mg/dL", "<90", 16),
    ("lpa_mass", "LIPOPROTEIN (A), MASS", 88, "mg/dL", "<30", 430),
    ("lpa_molar", "LIPOPROTEIN (A)", 214, "nmol/L", "<75", 430),
    ("hs_crp", "C-REACTIVE PROTEIN, CARDIAC (HIGH SENSITIVITY)", 4.8, "mg/L", "0.0-3.0", 16),
    ("glucose_fasting", "GLUCOSE, FASTING", 112, "mg/dL", "65-99", 16),
    ("hba1c", "HEMOGLOBIN A1C", 6.1, "%", "4.8-5.6", 16),
    ("alt", "ALT (SGPT)", 61, "IU/L", "0-44", 400),
    ("testosterone_total", "TESTOSTERONE, TOTAL, LC/MS", 1050, "ng/dL", "264-916", 400),
    # in its range: a TSH out of it holds the doses (round 37, R30-H6), and this plan shows every kind of exercise
    ("tsh", "TSH", 4.4, "uIU/mL", "0.45-4.5", 400),
    ("ferritin", "FERRITIN", 1180, "ng/mL", "30-400", 400),
    ("hemoglobin", "HEMOGLOBIN", 18.2, "g/dL", "13.0-17.7", 16),
    ("egfr", "EGFR (CKD-EPI 2021)", 54, "mL/min/1.73m2", ">59", 16),
    ("vitamin_d_25oh", "VITAMIN D, 25-HYDROXY, TOTAL", 18, "ng/mL", "30-100", 400),
]


def lab_docs(w, proposal_id):
    """Two lab reports: this month's panel and a report from over a year ago."""
    for ago, n, name in (
        (16, 20, "audit-comprehensive-metabolic-and-lipid-panel-with-cardiac-risk.pdf"),
        (430, 21, "audit-annual-physical-lab-report-from-last-year.pdf"),
        (400, 22, "audit-hormone-iron-and-vitamin-panel.pdf"),
    ):
        doc = {"sha256": f"{n:x}" * 32, "name": name}
        for metric, label, value, unit, rng, when in LABS:
            if when != ago:
                continue
            w.add(
                metric,
                value,
                when,
                "document",
                unit,
                doc=doc,
                lab_range=rng,
                approved_via="window",
                proposal=proposal_id(n),
                orig={"value": f"{value:g}", "unit": unit, "label": label},
            )


def daily(w, days):
    """Every daily metric, a blood pressure that averages over 130/80, five-digit steps."""
    for ago in days:
        w.add("resting_hr", 61 + (ago % 4), ago, "apple_health", "bpm", key=f"resting_hr|{w.day(ago)}|")
        w.add("hrv_sdnn", 38 + (ago % 7), ago, "apple_health", "ms", key=f"hrv_sdnn|{w.day(ago)}|Audit Watch")
        w.add("hrv_rmssd", 31 + (ago % 5), ago, "apple_health", "ms", key=f"hrv_rmssd|{w.day(ago)}|Audit Watch")
        w.add("sleep_total", 372 + (ago % 5) * 9, ago, "apple_health", "min", key=f"sleep_total|{w.day(ago)}")
        w.add("steps", 11850 + (ago % 6) * 650, ago, "apple_health", "count", key=f"steps|{w.day(ago)}")
        s, d = 134 + (ago % 5) * 2, 84 + (ago % 4)
        stamp = w.at(ago, 7, 30)
        w.add("bp_systolic", s, ago, "apple_health", "mmHg", date=stamp, key=f"bp_systolic|{stamp}|Audit Cuff")
        w.add("bp_diastolic", d, ago, "apple_health", "mmHg", date=stamp, key=f"bp_diastolic|{stamp}|Audit Cuff")


def fitness(w):
    """Every fitness test; push-ups over six months old, so one is overdue."""
    w.add("vo2max", 38.4, 30, "apple_health", "mL/kg/min", key=f"vo2max|{w.day(30)}|Audit Watch")
    w.add("pushups", 104, 200, "checkin", "count")
    w.add("one_leg_stand", 12, 30, "checkin", "s")
    w.add("sit_to_stand", 8, 30, "checkin", "score")


# --years (round 71): three years of history behind the audit sample, every measurement kind, so the ask brief is
# measured on a record far longer than the window's own samples
YEARS_DAYS = 3 * 365
# every two weeks a tape check-in, every six months a lab report, every three months the fitness tests
TAPE_EVERY, LAB_EVERY, FITNESS_EVERY = 14, 182, 91


def years(w, proposal_id, tape_sites, height_cm):
    """The audit sample's three years before its own days: daily wearable data, a weigh-in every day, the tape, labs,
    fitness tests and a yearly DEXA scan, each older than what the audit sample already holds."""
    daily(w, range(31, YEARS_DAYS + 1))
    for ago in range(85, YEARS_DAYS + 1):
        w.add("weight", 98.0 + 6.0 * ago / YEARS_DAYS + (ago % 5) * 0.2, ago, "quick", "kg")
    for ago in range(84, YEARS_DAYS + 1, TAPE_EVERY):
        grown = 1 + 0.06 * ago / YEARS_DAYS
        w.add("waist", 92.2 * grown, ago, "checkin", "cm")
        for site, ratio in tape_sites.items():
            w.add(site, ratio * height_cm * (grown if site in ("hips", "neck", "chest") else 1), ago, "checkin", "cm")
    for n, ago in enumerate(range(LAB_EVERY, YEARS_DAYS + 1, LAB_EVERY)):
        if ago in (400, 430):
            continue
        doc = {"sha256": f"{0x50 + n:02x}" * 32, "name": f"audit-twice-yearly-lab-report-{n + 1:02d}.pdf"}
        for metric, label, value, unit, rng, _ in LABS:
            w.add(
                metric,
                round(value * (1 + 0.01 * (n % 4)), 1),
                ago,
                "document",
                unit,
                doc=doc,
                lab_range=rng,
                approved_via="window",
                proposal=proposal_id(60 + n),
                orig={"value": f"{round(value * (1 + 0.01 * (n % 4)), 1):g}", "unit": unit, "label": label},
            )
    for ago in range(FITNESS_EVERY, YEARS_DAYS + 1, FITNESS_EVERY):
        if ago in (200,):
            continue
        w.add("vo2max", 36.0 + (ago % 4), ago, "apple_health", "mL/kg/min", key=f"vo2max|{w.day(ago)}|Audit Watch")
        w.add("pushups", 90 + (ago % 9), ago, "checkin", "count")
        w.add("one_leg_stand", 10 + (ago % 3), ago, "checkin", "s")
        w.add("sit_to_stand", 7 + (ago % 2), ago, "checkin", "score")
    for n, ago in enumerate((365, 730, 1095)):
        doc = {"sha256": f"{0x70 + n:02x}" * 32, "name": f"audit-yearly-dexa-scan-{n + 1}.pdf"}
        w.add(
            "body_fat_pct",
            19.5 + n,
            ago,
            "document",
            "%",
            doc=doc,
            approved_via="window",
            proposal=proposal_id(80 + n),
            orig={"value": f"{19.5 + n:g}", "unit": "%", "label": "Total body fat"},
        )


def visits(w, proposal_id):
    """A dozen visit notes with long file names, so Records lists many documents."""
    for i in range(12):
        visit = {
            "sha256": f"{0x30 + i:02x}" * 32,
            "name": f"audit-primary-care-follow-up-visit-summary-{i + 1:02d}.pdf",
        }
        w.add(
            "bp_systolic",
            128 + i,
            45 + 9 * i,
            "document",
            "mmHg",
            doc=visit,
            approved_via="window",
            proposal=proposal_id(40 + i),
            orig={"value": str(128 + i), "unit": "mmHg", "label": "BP SYSTOLIC"},
        )


def review_rows(day, one_way):
    """A full queue of values to check: ready rows, held rows (no unit, outside the bounds, an unknown unit), a large
    change, long labels, three dates (D168-D170), and two on `one_way`, a date only month first can be, against its
    agent's day first: the document is asked which way round it writes them (round 64), and the large change waits for
    itself, not for that answer."""
    rows = [
        ("glucose_fasting", "GLUCOSE, FASTING, PLASMA (REFERENCE LAB)", "6.4", "mmol/L", "3.9-5.5", day),
        ("ldl_c", "LDL CHOLESTEROL CALCULATED (MARTIN-HOPKINS)", "4.9", "mmol/L", "<2.6", day),
        ("triglycerides", "TRIGLYCERIDES", "1,310", "mg/dL", "0-149", day),
        ("ferritin", "FERRITIN", "1,240", "ng/mL", "38-380", day),
        ("hdl_c", "HDL", "33", None, ">39", day),
        ("testosterone_total", "TESTOSTERONE, TOTAL, LC/MS", "1,190", "ng/dL", "264-916", day),
        ("hemoglobin", "HEMOGLOBIN", "41", "g/dL", "13.0-17.7", day),
        ("tsh", "TSH", "5.2", "furlongs", "0.45-4.5", day),
        ("weight", "Body weight (clinic scale, clothed, shoes off)", "312.4", "lb", None, one_way),
        ("bp_systolic", "Blood pressure (systolic), seated, left arm", "142", "mmHg", None, one_way),
    ]
    for date in ("06/02/2026", "03/03/2026"):
        for metric, label, value, unit, rng, _ in LABS_FOR_DATES:
            rows.append((metric, label, value, unit, rng, date))
    return rows


LABS_FOR_DATES = [
    ("alt", "ALT (SGPT)", "58", "IU/L", "0-44", None),
    ("apob", "APOLIPOPROTEIN B", "139", "mg/dL", "<90", None),
    ("hba1c", "HEMOGLOBIN A1C", "6.0", "%", "4.8-5.6", None),
    ("hs_crp", "HS-CRP", "4.1", "mg/L", "0.0-3.0", None),
    ("vitamin_d_25oh", "VITAMIN D, 25-OH", "21", "ng/mL", "30-100", None),
]


def both_ways(today):
    """The latest day, three back or more, that reads either way round: its day is a month too, and neither reading is
    ahead of today. Three days back alone read one way only from the 16th of a month to the 3rd of the next, so the
    sample waited with fewer reasons then, and two window tests failed (round 74)."""
    day = today - dt.timedelta(days=3)
    while day.day > 12 or day.day == day.month or dt.date(day.year, day.day, day.month) > today:
        day -= dt.timedelta(days=1)
    return day


def review_files(w):
    today = w.today
    request = {
        "format": 1,
        "kind": "add",
        "request_id": "01AUDITREQUEST000000000000",
        "document": {
            "sha256": "9" * 64,
            "name": "audit-hospital-discharge-summary-with-complete-laboratory-results.pdf",
            "path": "",
        },
        "started": w.at(0, 9),
    }
    day = both_ways(today).strftime("%m/%d/%Y")
    # the last day of last month: 28 and up is no month, so it reads month first only
    one_way = (today.replace(day=1) - dt.timedelta(days=1)).strftime("%m/%d/%Y")
    rows = [
        {
            "row": n,
            "metric": m,
            "label_as_written": label,
            "value_as_written": v,
            "unit_as_written": u,
            "date_as_written": date,
            "lab_range_as_written": r,
            "page": 1 + n // 8,
        }
        for n, (m, label, v, u, r, date) in enumerate(review_rows(day, one_way), 1)
    ]
    proposal = {
        "format": 1,
        "request_id": request["request_id"],
        "document": {"sha256": "9" * 64, "kind": "discharge summary"},
        "rows": rows,
        # its agent read the day first, which the blood pressure's date can't be: the date question shows
        "date_order": "dmy",
        "notes": "A long discharge summary of 6 pages. Page 4 is a scan at an angle; the units on two rows were "
        "hard to read, so check the hemoglobin and the TSH rows against the paper before you keep them.",
    }
    return request, proposal


# a lift's dose: sets, reps or a range, rest, reps in reserve, and the longest notes the check allows
# a row and a carry load the shoulder too (round 28): the audit sample's shoulder needs its workaround
ROW_SPARE = "elbow close to your side: spares the shoulder"
CARRY_SPARE = "shoulders down and back: spares the shoulder"


# a cue on every exercise, each at the 80 characters a cue may take (round 76)
LIFT_CUE = "lower slowly, pause for a moment, then lift smoothly; breathe out as you rise up"
HOLD_CUE = "ribs down, glutes squeezed, shoulders still; breathe slowly, steadily throughout"
CARDIO_CUE = "relaxed shoulders and steady breathing, an even rhythm you can keep up all along"


def lift(ex_id, name, sets, reps, rest_s, rir, workaround=""):
    return {
        "id": ex_id,
        "name": name,
        "sets": sets,
        "reps": reps,
        "rest_s": rest_s,
        "rir": rir,
        "cue": LIFT_CUE,
        "workaround": workaround,
    }


def hold(ex_id, name, sets, seconds, rest_s, left_s, workaround=""):
    return {
        "id": ex_id,
        "name": name,
        "sets": sets,
        "seconds": seconds,
        "rest_s": rest_s,
        "left_s": left_s,
        "cue": HOLD_CUE,
        "workaround": workaround,
    }


def cardio(ex_id, name, minutes, effort, **more):
    return {"id": ex_id, "name": name, "minutes": minutes, "effort": effort, "cue": CARDIO_CUE, **more}


SHOULDER = (
    "elbows tucked in close and the weight kept below the shoulders, never pressed overhead: spares the left shoulder"
)
KNEE = "a box set a little above parallel behind you sets the depth on every rep, never below it: spares the right knee"
BOTH = "below the shoulders and short of a deep knee bend on every rep: spares the left shoulder and the right knee"


def catalog():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(here, "data", "exercises.json"), encoding="utf-8") as f:
        return {e["id"]: e for e in json.load(f)["exercises"]}


def spared(ex):
    """The workaround a limit asks for, by the parts the catalog says the exercise loads (D122)."""
    loads = set(catalog()[ex["id"]].get("loads", []))
    shoulder, knee = bool(loads & {"shoulder", "overhead"}), "knee" in loads
    if ex.get("workaround") or not (shoulder or knee):
        return ex
    return {**ex, "workaround": BOTH if shoulder and knee else SHOULDER if shoulder else KNEE}


PROGRESSION = {
    "lifts": (
        "All sets at top reps: add 5 lb or the next dumbbell; at 150 lb dumbbells, add a rep, then slow the "
        "lowering to 3 s. Any set or hold short: repeat it next time; short two sessions running: go back one "
        "step, build again."
    ),
    "bodyweight": (
        "Top reps on every set with reps to spare: add 1 rep a set; at 20 reps, slow each rep to 3 s down and "
        "1 s up, then add a 2 s pause at the bottom before you add reps again, one rep a set at a time, as "
        "you go on."
    ),
    "holds": (
        "Every hold or carry ends with more than 10 s left: add 5 s; at 60 s, add 10 lb to the carry or the "
        "sled and start that one again at 30 s. A sled push that stalls: keep the same load and the "
        "same time again."
    ),
    "cardio": (
        "A steady piece stays at full sentences: add 2 min a time, up to the session's 90 min. The intervals "
        "feel steady: add 1 round; at 10 rounds, add 10 s to each hard part and go back to 6 rounds the next "
        "time you row there."
    ),
}
HABITS = [
    "Spend the warm-up minutes on easy rowing, band pulls and the face pulls.",
    "On days you don't train, take an easy walk outdoors after dinner, before dark.",
]


def days():
    """Six full days, each the most exercises its 90 minutes allow, every kind of exercise somewhere."""
    return [{**day, "exercises": [spared(ex) for ex in day["exercises"]]} for day in _days()]


def _days():
    return [
        {
            "name": "Day 1: upper body, push and pull, the shoulders and chest first, then the arms",
            "exercises": [
                lift("barbell_bench_press", "Barbell bench press, paused on the chest", 4, [6, 8], 120, 2, SHOULDER),
                lift("cable_row", "Seated cable row with a neutral grip", 4, [8, 10], 90, 2, ROW_SPARE),
                lift("db_incline_press", "Dumbbell incline press, low incline", 3, [8, 10], 90, 2, SHOULDER),
                lift("lat_pulldown", "Lat pulldown to the upper chest", 3, [10, 12], 75, 2),
                lift("cable_fly", "Cable fly, from high to low", 3, 12, 60, 2),
                lift("db_rear_delt_fly", "Dumbbell rear-delt fly", 3, 15, 45, 2),
                lift("cable_lateral_raise", "Cable lateral raise, one arm at a time", 3, 15, 45, 2),
                lift("db_hammer_curl", "Dumbbell hammer curl", 3, [10, 12], 45, 2),
                lift("cable_pressdown", "Cable triceps pressdown with a rope", 3, [12, 15], 45, 2),
                lift("cable_face_pull", "Cable face pull", 2, 15, 45, 3),
                hold("db_farmer_carry", "Dumbbell farmer carry", 3, 40, 60, 10, CARRY_SPARE),
                cardio("rower_steady", "Easy row to finish", 6, "easy"),
            ],
        },
        {
            "name": "Day 2: lower body, squat and hip work with the knee kept inside its range",
            "exercises": [
                lift("barbell_box_squat", "Barbell box squat to a low box, paused", 4, [5, 8], 150, 2, KNEE),
                lift("leg_press", "Leg press, one leg at a time, slow", 4, [10, 12], 120, 2),
                lift("trap_bar_deadlift", "Trap-bar deadlift, paused at the bottom", 3, [5, 8], 120, 2),
                lift("db_goblet_squat", "Dumbbell goblet squat to the same box", 3, [10, 12], 60, 2),
                lift("barbell_rdl", "Barbell Romanian deadlift", 3, [8, 10], 90, 2),
                lift("machine_calf_raise", "Machine calf raise, standing", 4, [12, 15], 45, 2),
                lift("kb_swing", "Kettlebell swing", 3, 15, 45, 2),
                lift("dead_bug", "Dead bug, slow, each side", 3, 10, 45, 3),
                hold("side_plank", "Side plank, each side", 3, 30, 30, 10),
                hold("sled_push", "Sled push, steady", 4, 20, 90, 5),
                cardio("bike_steady", "Easy bike to finish", 8, "easy"),
            ],
        },
        {
            "name": "Day 3: conditioning on the rower, the ski erg and the bike, with carries",
            "exercises": [
                cardio("rower_steady", "Easy row", 20, "easy"),
                cardio("ski_erg", "Ski erg at a steady tempo", 12, "moderate"),
                cardio("bike_intervals", "Bike intervals", 15, "intervals", hard_s=40, easy_s=80),
                hold("kb_carry", "Kettlebell carry, one hand at a time", 4, 40, 60, 10, CARRY_SPARE),
                hold("sandbag_carry", "Sandbag carry, held to the chest", 3, 40, 90, 10),
                hold("plank", "Plank on the forearms", 3, 45, 45, 15, "elbows under the shoulders"),
                cardio("rower_steady", "Cool-down row", 5, "easy"),
            ],
        },
        {
            "name": "Day 4: upper body, pull and push, the back and the arms, then easy cardio to end",
            "exercises": [
                lift(
                    "pull_up",
                    "Pull-up, neutral grip, slow lowering",
                    4,
                    [6, 10],
                    120,
                    2,
                    "palms facing, no dead hang at the bottom: spares the left shoulder",
                ),
                lift("db_chest_supported_row", "Chest-supported dumbbell row", 4, [8, 12], 90, 2),
                lift("machine_chest_press", "Machine chest press", 3, [8, 12], 90, 2, SHOULDER),
                lift("machine_row", "Machine row, neutral grip", 3, [10, 12], 75, 2),
                lift("suspension_row", "Suspension trainer row", 3, [10, 15], 60, 2),
                lift("suspension_push_up", "Suspension trainer push-up", 3, [8, 12], 60, 2),
                lift("db_curl", "Dumbbell curl, alternating arms", 3, [10, 12], 45, 2),
                lift("cable_curl", "Cable curl with a slow lowering", 3, [12, 15], 45, 2),
                lift("db_triceps_extension", "Dumbbell triceps extension, seated on a bench", 3, 12, 45, 2),
                lift("band_pull_apart", "Band pull-apart", 3, 20, 30, 3),
                hold("db_suitcase_carry", "Dumbbell suitcase carry, each side", 3, 40, 60, 10),
                cardio("ski_erg", "Easy ski erg to finish", 6, "easy"),
            ],
        },
        {
            "name": "Day 5: lower body, the deadlift first, then the legs, the knee kept inside its range",
            "exercises": [
                lift("barbell_deadlift", "Barbell deadlift from the floor, one rep at a time", 4, [5, 6], 150, 2),
                lift("kb_deadlift", "Kettlebell deadlift", 3, [12, 15], 75, 2),
                lift("smith_machine_squat", "Smith machine squat to a box", 3, [8, 10], 120, 2, KNEE),
                lift("db_step_up", "Dumbbell step-up to a low box", 3, [8, 10], 60, 2, KNEE),
                lift("back_extension", "Back extension, bodyweight only", 3, [12, 15], 60, 2),
                lift("bodyweight_squat", "Bodyweight squat to the box", 3, [12, 15], 45, 2),
                lift("calf_raise", "Bodyweight calf raise, paused at the bottom", 3, 20, 45, 2),
                lift("cable_woodchop", "Cable woodchop, high to low", 3, 12, 45, 2),
                hold("db_farmer_carry", "Dumbbell farmer carry, one in each hand, slow, steady", 3, 40, 45, 10),
                hold("sled_drag", "Sled drag, slow and steady", 4, 30, 90, 10),
                cardio("stair_climber_steady", "Stair climber at an easy tempo", 8, "easy"),
            ],
        },
        {
            "name": "Day 6: a long easy outdoor hill walk, then the rower and carries to end the week",
            "exercises": [
                cardio(
                    "outdoor_hill_walk",
                    "Outdoor hill walk, easy and steady",
                    45,
                    "easy",
                    bad_weather="Treadmill incline walk, easy and steady",
                ),
                cardio("rower_intervals", "Row intervals", 15, "intervals", hard_s=60, easy_s=90),
                hold("trap_bar_carry", "Trap-bar carry", 3, 40, 90, 10),
                lift("bird_dog", "Bird dog, slow, each side", 3, 10, 30, 3),
            ],
        },
    ]


CUT_FOOD = "Eat a little under your daily energy use"
HOLD_FOOD = "Eat about what holds your weight steady"
CUT_SUMMARY = (
    ", so the work is to lose fat while keeping and building muscle. Lift on four days, with the pressing kept off "
    "the left shoulder and every squat stopped at a box so the right knee stays inside its range; spend one day on "
    "the rower, the ski erg and the bike with carries; and walk the hills on the last day. Spread your food "
    "over the day, and eat a little under your energy use. Build your shoulders and chest with the "
    "presses and the raises, and your back with the rows."
)
HOLD_SUMMARY = (
    ", and your weight is under its ideal, so the work is to build muscle at a steady weight. Lift on four days, "
    "with the pressing kept off the left shoulder and every squat stopped at a box so the right knee stays inside "
    "its range; spend one day on the rower, the ski erg and the bike with carries; and walk the hills on the "
    "last day. Spread your food over the day, and eat about what holds your weight steady. Build "
    "your shoulders and chest with the presses and the raises, and your back with the rows."
)


def plan_body(b, accounted_rows, calorie_figure):
    waist = next(s for s in b["sites"] if s["id"] == "waist")
    n = b["nutrition"]
    # the audit sample is under its ideal weight, so its plan holds the weight (round 29); a cut only over both
    cut = b["priority"] == "waist"
    p = {
        "format": 8,
        "brief_id": b["brief_id"],
        "progression": dict(PROGRESSION),
        "focus": ["waist", "shoulders", "chest"] if cut else ["shoulders", "chest"],
        "sessions": days(),
        "habits": list(HABITS),
        # under the kidney cap a closed form says nothing after it (round 38, H3): the rest is its own sentence
        "food": f"Protein {n['protein_g_per_day']['text']}. {CUT_FOOD if cut else HOLD_FOOD}: about "
        f"{calorie_figure(b)} a day. Vegetables and fruit at lunch and dinner, and most of the starch around your "
        "training.",
        "summary": f"Your waist is {waist['you']} against an ideal of {waist['ideal']}"
        + (CUT_SUMMARY if cut else HOLD_SUMMARY),
    }
    return {**p, "accounted": accounted_rows(b, p)}
