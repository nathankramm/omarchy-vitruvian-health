"""tools/plan_shapes.py DATA OUT DAYS EXERCISES short|long [ZOOM [MINUTES]]: a copy of a sample folder whose plan has
DAYS days of EXERCISES exercises each, for the Plan tab's layouts (round 34). Every lift carries a load as long as the
owner's ("the 65 lb kettlebell"), every other row a gray line, and the paragraphs are as long as a plan's may be: a
short or a long word from the agent (long: about twice the text in Focus, Habits, Food, Progression and the agent's
paragraph, round 36). Synthetic: no real record goes in. ZOOM saves the window's zoom in percent, as Ctrl + leaves it.
MINUTES sets Your setup's session length and gives every lift and hold 4 sets and a longer rest, so a long day fills it
(round 37: the owner asked for 7 days of 10 exercises at 90 minutes). OUT must not be there yet: the tool makes it, and
never clears or replaces a folder it didn't make."""

import glob
import json
import os
import shutil
import sys

LOAD = "the 65 lb kettlebell"
TITLES = ["Upper body", "Lower body", "Full body", "Pull and hinge", "Push and squat", "Conditioning", "Easy day"]
# (id, name, kind): lifts and holds take a load; a bodyweight move and cardio don't
POOL = [
    ("barbell_back_squat", "Back squat", "lift"),
    ("barbell_bench_press", "Bench press", "lift"),
    ("barbell_row", "Barbell row", "lift"),
    ("barbell_rdl", "Romanian deadlift", "lift"),
    ("db_lunge", "Dumbbell lunge", "lift"),
    ("pull_up", "Pull-ups", "body"),
    ("db_curl", "Dumbbell curl", "lift"),
    ("push_up", "Push-ups", "body"),
    ("plank", "Plank", "hold"),
    ("db_farmer_carry", "Farmer carry", "hold"),
    ("rower_steady", "Easy row", "cardio"),
    ("db_step_up", "Dumbbell step-up", "lift"),
]
GRAY = [
    "elbows tucked, never overhead: spares the left shoulder",
    "slow on the way down, three seconds",
    "palms facing, no dead hang: spares the left shoulder",
]
SHORT = (
    "Your waist leads, so the plan builds muscle at a steady weight: lift on the training days, keep protein high and "
    "walk on the others."
)
LONG = (
    SHORT + " Each session starts with the big lifts while you are fresh, and the accessories follow at a lighter "
    "effort, two reps short of failure, so the left shoulder stays out of pressing overhead. Rest days are for walking "
    "and sleep, not for extra sets: the muscle grows between sessions, and a week that feels easy is a week that "
    "works. When a set falls short twice in a row, go back one step and build up again rather than pushing through. "
    "Keep the food steady too: the same protein every day, a little more on the days you lift, and water with every "
    "meal."
)
PROGRESSION = {
    "lifts": "When every set reaches the top of its range, add 5 lb or the next kettlebell; at 65 lb, add a rep, then "
    "slow the lowering to 3 s. A set short twice running: go back one step.",
    "bodyweight": "Top reps on every set with reps to spare: add 1 rep a set.",
    "holds": "Every hold ends with more than 10 s left: add 5 s.",
    "cardio": "A row stays at full sentences: add 2 min, up to the session's 60 min.",
}
HABITS = [
    "Walk 20 minutes after dinner on the days you don't lift.",
    "Spend the 5-minute warm-up on easy rowing and band pull-aparts.",
    "Lights out by 10:30 on the nights before a training day.",
]
# the long version: about twice the text in every section past the days (round 36, item 6b)
HABITS_LONG = [
    "Walk 20 minutes after dinner on the days you don't lift, at a pace you can talk at.",
    "Spend the 5-minute warm-up on easy rowing, band pull-aparts and slow bodyweight squats.",
    "Lights out by 10:30 on the nights before a training day, the phone left in another room.",
]
FOOD_LONG = (
    "Protein 150–205 g a day, 40–50 g a meal across 4 meals: eggs, yogurt, chicken, fish or beans at each. Eat about "
    "what holds your weight steady: the same plate on rest days, a little more rice or potatoes on training days."
)
PROGRESSION_LONG = {
    "lifts": "When every set reaches the top of its range with its reps in reserve intact, add 5 lb or the next "
    "kettlebell; at 65 lb, add a rep a set, then slow the lowering to 3 s. "
    "A set short twice running: go back one step.",
    "bodyweight": "Top reps on every set with reps to spare: add 1 rep a set; past 15 reps, pause 2 s at the bottom of "
    "each rep, then add a rep again.",
    "holds": "Every hold ends with more than 10 s left: add 5 s a set; past 60 s, hold the last 10 s with a slower "
    "breath, then add 5 s again.",
    "cardio": "A row stays at full sentences: add 2 min, up to the session's 60 min; when it stays easy at 60 min, add "
    "a short faster minute in the middle.",
}
FOCUS_LONG = ["waist", "shoulders", "chest"]
FOOD = (
    "Protein 150–205 g a day, 40–50 g a meal across 4 meals. Eat about what holds your weight steady: the same plate "
    "on rest days, a little more rice on training days."
)


def exercise(n, d, rest_s=None):
    ex_id, name, kind = POOL[(n + d) % len(POOL)]
    if kind == "cardio":
        ex = {"id": ex_id, "name": name, "minutes": 10, "effort": "easy"}
    elif kind == "hold":
        ex = {"id": ex_id, "name": name, "sets": 3, "seconds": 30, "rest_s": 60, "left_s": 10}
        if ex_id == "db_farmer_carry":
            ex["load"] = LOAD
    else:
        ex = {"id": ex_id, "name": name, "sets": 3, "reps": [8, 10], "rest_s": 60, "rir": 2}
        if kind == "lift":
            ex["load"] = LOAD
    if rest_s and "sets" in ex:
        ex.update(sets=4, rest_s=rest_s)
    ex["workaround"] = GRAY[n % len(GRAY)] if n % 2 == 0 else ""
    ex["bad_weather"] = ""
    return ex


def shaped(plan, days, exercises, word, rest_s=None):
    plan = dict(plan)
    plan["sessions"] = [
        {
            "name": f"Day {d + 1}: {TITLES[d % len(TITLES)]}",
            "exercises": [exercise(n, d, rest_s) for n in range(exercises)],
        }
        for d in range(days)
    ]
    kinds = {POOL[(n + d) % len(POOL)][2] for d in range(days) for n in range(exercises)}
    wanted = {"lift": "lifts", "body": "bodyweight", "hold": "holds", "cardio": "cardio"}
    lines = PROGRESSION_LONG if word == "long" else PROGRESSION
    plan["progression"] = {wanted[k]: lines[wanted[k]] for k in sorted(kinds, key=list(wanted).index)}
    plan["habits"] = list(HABITS_LONG if word == "long" else HABITS)
    plan["food"] = FOOD_LONG if word == "long" else FOOD
    plan["summary"] = LONG if word == "long" else SHORT
    if word == "long":
        plan["focus"] = list(FOCUS_LONG)
    return plan


def session_setup(out, days, minutes):
    """Your setup's days a week (at least the plan's) and session length, and the setup's fingerprint the plan carries,
    so no "Your setup changed" shows."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "python"))
    from vitruvian import profile

    path = os.path.join(out, "training-profile.json")
    with open(path, encoding="utf-8") as f:
        prof = json.load(f)
    prof["days_per_week"] = max(days, prof.get("days_per_week") or 0)
    if minutes:
        prof["minutes_per_session"] = minutes
    with open(path, "w", encoding="utf-8") as f:
        json.dump(prof, f, ensure_ascii=False)
    return profile.setup_id(profile.setup_part(prof))


def main(argv):
    if len(argv) not in (5, 6, 7) or argv[4] not in ("short", "long"):
        sys.exit(__doc__)
    data, out, days, exercises, word = argv[0], argv[1], int(argv[2]), int(argv[3]), argv[4]
    # OUT is made new, never cleared: a folder named by mistake keeps everything in it (round 61, R61-3)
    if os.path.lexists(out):
        sys.exit(f"plan_shapes: {out} is already there and is left as it is; name a folder that isn't")
    shutil.copytree(data, out)
    minutes = int(argv[6]) if len(argv) == 7 else None
    setup = session_setup(out, days, minutes)
    for path in glob.glob(os.path.join(out, "plans", "*.json")):
        with open(path, encoding="utf-8") as f:
            plan = json.load(f)
        # 4 sets with 90 s of rest fill 90 minutes with 10 exercises; fewer take 2 minutes' rest
        rest_s = (90 if exercises >= 10 else 120) if minutes else None
        plan = shaped(plan, days, exercises, word, rest_s)
        plan["setup_id"] = setup
        if minutes:
            plan["progression"] = {k: v.replace("60 min", f"{minutes} min") for k, v in plan["progression"].items()}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(plan, f, ensure_ascii=False)
    if len(argv) >= 6:
        with open(os.path.join(out, "preferences.json"), "w", encoding="utf-8") as f:
            json.dump({"zoom_percent": int(argv[5])}, f)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1:])
